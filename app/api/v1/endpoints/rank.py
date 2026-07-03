"""
排名查询 API

提供分数排名查询接口。
优先使用真实一分一段数据（data/rank_data.json），无真实数据时降级到估算算法。
支持按 省份/年份/科类 动态查询，并返回对应年份的批次线。

v2.0: 新增基于真实录取数据的冲稳保预测算法
"""
from pathlib import Path
from fastapi import APIRouter
from typing import Dict, Any, Optional, Tuple, List
from pydantic import BaseModel
import json

router = APIRouter()

# ========== 路径计算 ==========
# rank.py 位于：zhiyuan-backend/app/api/v1/endpoints/rank.py
# parents[0] = endpoints/
# parents[1] = v1/
# parents[2] = api/
# parents[3] = app/
# parents[4] = zhiyuan-backend/  ← 项目根目录
BASE_DIR = Path(__file__).resolve().parents[4]
DATA_FILE = BASE_DIR / "data" / "rank_data.json"
SCHOOL_DATA_FILE = BASE_DIR / "data" / "school_admission_data.json"

# ========== 内存缓存 ==========
# _rank_cache: { "河南省:2026:物理类": {750:1, 700:48, ...}, ... }
# _batch_lines: { "河南省:2026:物理类": {"undergraduate_line":419, ...}, ... }
# _school_cache: { "河南省:物理类": [{"school": "...", "min_rank": ...}, ...] }
_rank_cache: Dict[str, Dict[int, int]] = {}
_batch_lines: Dict[str, Dict[str, int]] = {}
_school_cache: Dict[str, List[Dict[str, Any]]] = {}


def _load_rank_data() -> None:
    """启动时加载一分一段JSON数据到内存"""
    global _rank_cache, _batch_lines
    if not DATA_FILE.exists():
        print(f"[Rank] 未找到一分一段数据文件：{DATA_FILE}，将使用估算算法")
        return
    try:
        with DATA_FILE.open("r", encoding="utf-8") as f:
            data = json.load(f)
        count = 0
        for province, years in data.items():
            if province == "meta":
                continue
            for year, subjects in years.items():
                for subject, content in subjects.items():
                    key = f"{province}:{year}:{subject}"
                    if isinstance(content, dict) and "rank_data" in content:
                        rank_table = content["rank_data"]
                        _rank_cache[key] = {
                            int(k): v for k, v in rank_table.items()
                        }
                        if "batch_lines" in content:
                            _batch_lines[key] = content["batch_lines"]
                        count += 1
                    elif isinstance(content, dict):
                        _rank_cache[key] = {
                            int(k): v for k, v in content.items()
                            if k not in ("total_candidates", "batch_lines")
                        }
                        count += 1
        meta = data.get("meta", {})
        src = meta.get("data_source", meta.get("source", "未知"))
        print(f"[Rank] [OK] 已加载一分一段数据：{count} 个表，来源：{src}")
        if meta.get("update_time"):
            print(f"[Rank]   更新时间：{meta['update_time']}")
        if _batch_lines:
            print(f"[Rank]   已加载 {len(_batch_lines)} 个批次线配置")
    except Exception as e:
        print(f"[Rank] [WARN] 加载一分一段数据失败：{e}")


def _load_school_data() -> None:
    """启动时加载学校录取数据到内存"""
    global _school_cache
    if not SCHOOL_DATA_FILE.exists():
        print(f"[Rank] 未找到学校录取数据文件：{SCHOOL_DATA_FILE}，将使用估算算法")
        return
    try:
        with SCHOOL_DATA_FILE.open("r", encoding="utf-8") as f:
            data = json.load(f)
        
        count = 0
        for province, subjects in data.items():
            if province == "meta":
                continue
            for subject, years in subjects.items():
                key = f"{province}:{subject}"
                _school_cache[key] = []
                
                # 加载该省份+科类的所有年份数据
                for year, schools in years.items():
                    if year == "meta":
                        continue
                    for school_info in schools:
                        _school_cache[key].append({
                            "school": school_info["school"],
                            "min_score": school_info["min_score"],
                            "min_rank": school_info["min_rank"],
                            "type": school_info.get("type", "公办"),
                            "batch": school_info.get("batch", "本二"),
                            "year": int(year)
                        })
                    count += 1
        
        print(f"[Rank] [OK] 已加载学校录取数据：{count} 条记录")
        print(f"[Rank]   覆盖省份/科类：{list(_school_cache.keys())}")
    except Exception as e:
        print(f"[Rank] [WARN] 加载学校录取数据失败：{e}")


_load_rank_data()
_load_school_data()


def _normalize_subject(subject: str) -> str:
    """科目类型归一化"""
    s = subject.strip()
    if s in ("物理", "理科", "物理类", "物化政", "物化生", "物化地"):
        return "物理类"
    if s in ("历史", "文科", "历史类", "历政地", "历政生", "历政化"):
        return "历史类"
    return s


def _get_real_rank(
    score: int, province: str, subject: str, year: int = 2026
) -> Optional[Tuple[int, int]]:
    """
    用真实一分一段数据查询位次。
    返回 (province_rank, same_score_count)；无真实数据返回 None。
    """
    subject_norm = _normalize_subject(subject)
    key = f"{province}:{year}:{subject_norm}"
    table = _rank_cache.get(key)
    if not table:
        return None

    sorted_scores = sorted(table.keys(), reverse=True)

    # 分数超过最高记录 → 第1名
    if score >= sorted_scores[0]:
        return 1, 1

    # 精确匹配
    if score in table:
        rank = table[score]
        idx = sorted_scores.index(score)
        if idx + 1 < len(sorted_scores):
            next_score = sorted_scores[idx + 1]
            same_count = rank - table[next_score]
        else:
            same_count = max(1, int(rank * 0.05))
        return rank, max(1, same_count)

    # 线性插值：找到上下两个相邻分数
    upper_score = None
    lower_score = None
    for s in sorted_scores:
        if s <= score:
            lower_score = s
            break
        upper_score = s

    if lower_score is None:
        min_score = sorted_scores[-1]
        return table[min_score], 1

    if upper_score is None:
        return None

    rank_upper = table[upper_score]
    rank_lower = table[lower_score]
    ratio = (score - lower_score) / (upper_score - lower_score)
    estimated_rank = int(rank_lower + (rank_upper - rank_lower) * (1 - ratio))
    same_score_count = max(1, int((rank_upper - rank_lower) * 0.5))
    return max(1, estimated_rank), same_score_count


def _get_batch_lines(province: str, subject: str, year: int = 2026) -> Dict[str, Any]:
    """获取对应省份/年份/科类的批次线"""
    subject_norm = _normalize_subject(subject)
    key = f"{province}:{year}:{subject_norm}"
    return _batch_lines.get(key, {})


# ========== 请求/响应模型 ==========
class RankQueryRequest(BaseModel):
    score: int
    province: str
    subject_category: str
    year: int = 2026


# ========== 冲稳保预测算法 ==========
def predict_schools(
    province: str, 
    subject: str, 
    user_rank: int, 
    years_back: int = 3
) -> List[Dict[str, Any]]:
    """
    基于真实录取数据预测冲稳保学校
    
    算法逻辑：
    - 冲：往年录取位次比用户位次高20-50%（更难的学校）
    - 稳：往年录取位次接近用户位次±20%
    - 保：往年录取位次比用户位次低30-50%（更安全的学校）
    
    Args:
        province: 省份（如 "河南省"）
        subject: 科目类别（如 "物理类"）
        user_rank: 用户位次
        years_back: 往前推几年数据（默认3年）
    
    Returns:
        包含冲稳保学校的列表，每个元素包含 {name, probability, tier}
    """
    subject_norm = _normalize_subject(subject)
    key = f"{province}:{subject_norm}"
    schools_data = _school_cache.get(key, [])
    
    if not schools_data:
        print(f"[Rank] [WARN] 未找到 {key} 的录取数据，使用估算算法")
        return _estimate_schools_fallback(user_rank, subject_norm)
    
    # 冲稳保范围定义
    chong_min = int(user_rank * 0.5)  # 冲：位次比用户高50%-20%
    chong_max = int(user_rank * 0.8)
    wen_min = int(user_rank * 0.8)    # 稳：位次接近用户±20%
    wen_max = int(user_rank * 1.2)
    bao_min = int(user_rank * 1.2)    # 保：位次比用户低20%-50%
    bao_max = int(user_rank * 1.5)
    
    chong_schools = []
    wen_schools = []
    bao_schools = []
    
    # 统计每个学校近3年的平均录取位次
    school_stats = {}
    for record in schools_data:
        school_name = record["school"]
        if school_name not in school_stats:
            school_stats[school_name] = {
                "ranks": [],
                "type": record["type"],
                "batch": record["batch"]
            }
        school_stats[school_name]["ranks"].append(record["min_rank"])
    
    # 计算每个学校的平均录取位次
    for school_name, stats in school_stats.items():
        avg_rank = sum(stats["ranks"]) // len(stats["ranks"])
        
        # 判断属于哪个档次
        if chong_min <= avg_rank <= chong_max:
            # 冲：计算录取概率（位次越接近用户，概率越高）
            probability = int(80 - (avg_rank - chong_min) / (chong_max - chong_min) * 50)
            chong_schools.append({
                "name": school_name,
                "probability": max(20, min(50, probability)),
                "tier": "chong",
                "avg_rank": avg_rank,
                "type": stats["type"]
            })
        elif wen_min <= avg_rank <= wen_max:
            # 稳：计算录取概率
            if avg_rank <= user_rank:
                probability = int(85 - (user_rank - avg_rank) / (user_rank * 0.2) * 20)
            else:
                probability = int(75 - (avg_rank - user_rank) / (user_rank * 0.2) * 30)
            wen_schools.append({
                "name": school_name,
                "probability": max(50, min(90, probability)),
                "tier": "wen",
                "avg_rank": avg_rank,
                "type": stats["type"]
            })
        elif bao_min <= avg_rank <= bao_max:
            # 保：计算录取概率（位次越低，概率越高）
            probability = int(95 - (avg_rank - bao_min) / (bao_max - bao_min) * 20)
            bao_schools.append({
                "name": school_name,
                "probability": max(80, min(99, probability)),
                "tier": "bao",
                "avg_rank": avg_rank,
                "type": stats["type"]
            })
    
    # 按录取概率排序，每个档次取前3所
    chong_schools.sort(key=lambda x: x["probability"], reverse=True)
    wen_schools.sort(key=lambda x: x["probability"], reverse=True)
    bao_schools.sort(key=lambda x: x["probability"], reverse=True)
    
    # 优先选择公办学校
    chong_selected = _prioritize_public(chong_schools, 3)
    wen_selected = _prioritize_public(wen_schools, 3)
    bao_selected = _prioritize_public(bao_schools, 3)
    
    # 合并结果
    result = []
    for school in chong_selected + wen_selected + bao_selected:
        result.append({
            "name": school["name"],
            "probability": school["probability"],
            "tier": school["tier"]
        })
    
    return result


def _prioritize_public(schools: List[Dict], count: int) -> List[Dict]:
    """优先选择公办学校"""
    if len(schools) <= count:
        return schools
    
    public = [s for s in schools if s.get("type") == "公办"]
    private = [s for s in schools if s.get("type") == "民办"]
    
    selected = public[:count]
    if len(selected) < count:
        selected.extend(private[:count - len(selected)])
    
    return selected


def _estimate_schools_fallback(user_rank: int, subject: str) -> List[Dict[str, Any]]:
    """降级算法：无真实数据时估算推荐学校"""
    if subject == "物理类":
        if user_rank <= 1500:
            return [
                {"name": "清华大学", "probability": 25, "tier": "chong"},
                {"name": "北京大学", "probability": 28, "tier": "chong"},
                {"name": "复旦大学", "probability": 40, "tier": "wen"},
            ]
        elif user_rank <= 8000:
            return [
                {"name": "中山大学", "probability": 35, "tier": "chong"},
                {"name": "华南理工大学", "probability": 55, "tier": "wen"},
                {"name": "暨南大学", "probability": 80, "tier": "bao"},
            ]
        elif user_rank <= 30000:
            return [
                {"name": "深圳大学", "probability": 40, "tier": "chong"},
                {"name": "广东工业大学", "probability": 65, "tier": "wen"},
                {"name": "广州大学", "probability": 85, "tier": "bao"},
            ]
        elif user_rank <= 80000:
            return [
                {"name": "广东工业大学(揭阳)", "probability": 35, "tier": "chong"},
                {"name": "佛山科学技术学院", "probability": 60, "tier": "wen"},
                {"name": "嘉应学院", "probability": 88, "tier": "bao"},
            ]
        else:
            return [
                {"name": "韶关学院", "probability": 30, "tier": "chong"},
                {"name": "惠州学院", "probability": 55, "tier": "wen"},
                {"name": "广东工商职业技术大学", "probability": 90, "tier": "bao"},
            ]
    else:
        # 历史类类似逻辑
        return [
            {"name": "北京大学", "probability": 25, "tier": "chong"},
            {"name": "复旦大学", "probability": 40, "tier": "wen"},
            {"name": "武汉大学", "probability": 85, "tier": "bao"},
        ]


def estimate_reachable_range(score: int, province_rank: int, subject: str) -> Dict[str, str]:
    """根据分数和位次估算可触达院校范围"""
    is_phy = subject == "物理类"
    if is_phy:
        if province_rank <= 1500:
            return {"min": "保底985", "mid": "重点985", "max": "清北复交"}
        elif province_rank <= 8000:
            return {"min": "211院校", "mid": "985院校", "max": "顶尖985"}
        elif province_rank <= 30000:
            return {"min": "一本保底", "mid": "211院校", "max": "中坚985"}
        elif province_rank <= 80000:
            return {"min": "二本保底", "mid": "一本院校", "max": "末流211"}
        else:
            return {"min": "民办/专科", "mid": "二本院校", "max": "一本压线"}
    else:
        if province_rank <= 500:
            return {"min": "保底985", "mid": "重点985", "max": "清北复交"}
        elif province_rank <= 3000:
            return {"min": "211院校", "mid": "985院校", "max": "顶尖985"}
        elif province_rank <= 15000:
            return {"min": "一本保底", "mid": "211院校", "max": "中坚985"}
        elif province_rank <= 50000:
            return {"min": "二本保底", "mid": "一本院校", "max": "末流211"}
        else:
            return {"min": "民办/专科", "mid": "二本院校", "max": "一本压线"}


@router.post("/query")
async def query_rank(request: RankQueryRequest) -> Dict[str, Any]:
    """
    查询分数排名
    
    - **province**: 省份（如 "河南省"）
    - **year**: 年份（如 2026）
    - **subject_category**: 科目类别（"物理类" / "历史类" / "理科" / "文科"）
    - **score**: 高考分数（0-750）
    """
    # 优先用真实一分一段数据
    real_result = _get_real_rank(
        request.score, request.province, request.subject_category, request.year
    )
    
    if real_result:
        province_rank, same_score_count = real_result
        data_source = "real"
        note = f"数据来源：{request.year}年{request.province}一分一段表（官方）"
    else:
        # 降级：用估算算法
        province_rank, same_score_count = estimate_rank(
            request.score, request.province, request.subject_category, request.year
        )
        data_source = "estimate"
        note = f"排名为估算值，{request.year}年数据未收录，实际以考试院公布为准"
    
    subject_norm = _normalize_subject(request.subject_category)
    
    # 使用真实录取数据预测冲稳保学校
    sample_schools = predict_schools(
        request.province, subject_norm, province_rank
    )
    
    reachable_range = estimate_reachable_range(
        request.score, province_rank, subject_norm
    )
    
    # 获取对应年份的批次线
    batch_lines = _get_batch_lines(
        request.province, request.subject_category, request.year
    )
    
    return {
        "code": 0,
        "message": "success",
        "data": {
            "score": request.score,
            "province": request.province,
            "subject_category": request.subject_category,
            "year": request.year,
            "province_rank": province_rank,
            "same_score_count": same_score_count,
            "reachable_range": reachable_range,
            "sample_schools": sample_schools,
            "batch_lines": batch_lines,
            "data_source": data_source,
        },
        "meta": {
            "timestamp": "2026-06-28T16:00:00Z",
            "request_id": f"rank-{request.score}-{request.year}",
            "note": note,
        },
    }

# ========= 降级估算算法 =========
def _is_physics(subject: str) -> bool:
    """判断是否为物理类"""
    return _normalize_subject(subject) == "物理类"


def _get_default_rank_table(subject_norm: str) -> Dict[int, int]:
    """默认抽样数据（用于降级）"""
    if subject_norm == "物理类":
        return {
            750: 1, 700: 100, 680: 500, 650: 3000, 630: 8000,
            600: 20000, 580: 35000, 550: 60000, 520: 90000,
            500: 120000, 480: 150000, 450: 185000, 420: 220000,
            400: 250000, 350: 300000, 300: 350000, 200: 400000,
        }
    else:
        return {
            750: 1, 700: 30, 680: 100, 650: 500, 630: 1500,
            600: 5000, 580: 10000, 550: 22000, 520: 38000,
            500: 55000, 480: 75000, 450: 100000, 420: 125000,
            400: 150000, 350: 185000, 300: 220000, 200: 260000,
        }


def estimate_rank(score: int, province: str, subject: str, year: int = 2026) -> Tuple[int, int]:
    """降级估算算法（无真实数据时使用）"""
    subject_norm = _normalize_subject(subject)
    key = f"{province}:{year}:{subject_norm}"
    table = _rank_cache.get(key)
    if not table or score < 0:
        total = 500000 if _is_physics(subject) else 300000
        est_rank = int(total * (1 - score / 750))
        return max(1, est_rank), max(1, int(est_rank * 0.08))
    
    sorted_scores = sorted(table.keys(), reverse=True)
    if score >= sorted_scores[0]:
        return 1, 1
    
    lower_score = None
    upper_score = None
    for s in sorted_scores:
        if s <= score:
            lower_score = s
            break
        upper_score = s
    
    if lower_score is None:
        return table[sorted_scores[-1]], 1
    if upper_score is None:
        return table[lower_score], max(1, int(table[lower_score] * 0.06))
    
    rank_upper = table[upper_score]
    rank_lower = table[lower_score]
    ratio = (score - lower_score) / (upper_score - lower_score)
    est_rank = int(rank_lower + (rank_upper - rank_lower) * (1 - ratio))
    same_count = max(1, int((rank_upper - rank_lower) * 0.5))
    return max(1, est_rank), same_count
