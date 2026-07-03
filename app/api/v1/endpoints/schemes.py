"""
志愿方案 API - 根据考生位次 + 历年录取位次 智能推荐冲稳保院校
"""
import json
import os
import random
from pathlib import Path
from fastapi import APIRouter
from pydantic import BaseModel
from typing import List, Optional

router = APIRouter()

# ========== 数据加载 ==========
BASE_DIR = Path(__file__).resolve().parents[4]
SCHOOL_DATA_FILE = BASE_DIR / "data" / "school_rank_data.json"
RANK_DATA_FILE = BASE_DIR / "data" / "rank_data.json"

_school_data = None  # 院校录取位次数据（内存缓存）
_rank_data = None   # 一分一段数据（内存缓存）


def _load_data():
    """启动时加载院校录取位次数据 + 一分一段数据到内存"""
    global _school_data, _rank_data

    # 加载院校数据
    if not SCHOOL_DATA_FILE.exists():
        print(f"[Schemes] 未找到院校录取位次数据文件：{SCHOOL_DATA_FILE}")
    else:
        try:
            with open(SCHOOL_DATA_FILE, "r", encoding="utf-8") as f:
                _school_data = json.load(f)
            school_count = len(_school_data.get("schools", []))
            print(f"[Schemes] [OK] 已加载院校录取位次数据：{school_count} 所院校")
        except Exception as e:
            print(f"[Schemes] ❌ 加载院校数据失败：{e}")

    # 加载一分一段数据
    if not RANK_DATA_FILE.exists():
        print(f"[Schemes] 未找到一分一段数据文件：{RANK_DATA_FILE}")
    else:
        try:
            with open(RANK_DATA_FILE, "r", encoding="utf-8") as f:
                _rank_data = json.load(f)
            print(f"[Schemes] [OK] 已加载一分一段数据")
        except Exception as e:
            print(f"[Schemes] ❌ 加载一分一段数据失败：{e}")


# 启动时自动加载
_load_data()


# ========== 辅助函数 ==========
def _query_rank_from_data(province: str, year: int, subject_category: str, score: int) -> Optional[int]:
    """
    从内置的一分一段数据里查询位次
    数据格式：{"河南省": {"2026": {"物理类": {"rank_data": {"750": 1, "503": 185729, ...}, ...}}}
    """
    if not _rank_data:
        return None

    # 匹配省份
    province_key = None
    for k in _rank_data.keys():
        if k == "meta":
            continue
        if province in k or k in province:
            province_key = k
            break
    
    if not province_key or province_key not in _rank_data:
        return None

    # 匹配年份
    year_str = str(year)
    if year_str not in _rank_data[province_key]:
        # 如果找不到精确年份，找最接近的
        available_years = [int(y) for y in _rank_data[province_key].keys()]
        if not available_years:
            return None
        closest_year = min(available_years, key=lambda y: abs(y - year))
        year_str = str(closest_year)
        print(f"[Schemes] [WARN] 未找到 {year} 年数据，使用 {closest_year} 年数据")

    # 匹配科目类型
    subject_key = None
    year_data = _rank_data[province_key][year_str]
    
    # 处理两种可能的数据格式
    if "rank_data" in year_data:
        # 格式1：{"物理类": {"rank_data": {...}, "batch_lines": {...}}
        for k in year_data.keys():
            if subject_category in k or k in subject_category:
                subject_key = k
                break
    else:
        # 格式2：直接是科目类型
        for k in year_data.keys():
            if subject_category in k or k in subject_category:
                subject_key = k
                break
    
    if not subject_key:
        return None

    # 获取 rank_data
    if "rank_data" in year_data[subject_key]:
        rank_table = year_data[subject_key]["rank_data"]
    else:
        rank_table = year_data[subject_key]

    # 精确匹配
    score_str = str(score)
    if score_str in rank_table:
        return rank_table[score_str]

    # 线性插值（找最接近的两个分数）
    scores = sorted([int(s) for s in rank_table.keys()], reverse=True)
    
    for i, s in enumerate(scores):
        if s <= score and i > 0:
            # 插值：score 在 scores[i-1] 和 scores[i] 之间
            s_high = scores[i-1]
            s_low = scores[i]
            r_high = rank_table[str(s_high)]
            r_low = rank_table[str(s_low)]
            ratio = (score - s_low) / (s_high - s_low)
            rank = int(r_low + (r_high - r_low) * ratio)
            return rank
        elif s > score:
            continue

    # 如果分数比所有数据都高，返回最高位次
    return rank_table[str(scores[0])] if scores else None


# ========== 请求模型 ==========
class SchemeRequest(BaseModel):
    province: str = "河南省"
    year: int = 2026
    subject_category: str = "物理"
    score: int = 503
    province_rank: Optional[int] = None  # 全省位次（前端已计算好，或后端自动查）


# ========== 核心推荐算法 ==========
def _recommend_schools(req: SchemeRequest) -> dict:
    """
    根据考生位次，匹配历年录取位次，推荐冲稳保院校
    返回格式：{"chong": [...], "wen": [...], "bao": [...]}

    分类逻辑（位次数字越小 = 排名越靠前 = 越难录）：
    - 冲：院校平均位次 < 考生位次 × 0.85（院校比考生难录15%以上）
    - 稳：院校平均位次在 考生位次×0.85 ~ 考生位次×1.15 之间
    - 保：院校平均位次 > 考生位次 × 1.15（院校比考生容易录15%以上）
    """
    if not _school_data:
        return _default_recommend(req)

    student_rank = req.province_rank

    # 如果没有传位次，自动查一分一段表
    if not student_rank:
        student_rank = _query_rank_from_data(req.province, req.year, req.subject_category, req.score)
        if not student_rank:
            print(f"[Schemes] [WARN] 无法查询到位次，使用默认推荐")
            return _default_recommend(req)
        print(f"[Schemes] 自动查询到位次：{req.score}分 → {student_rank}名")

    schools = _school_data.get("schools", [])
    chong, wen, bao = [], [], []

    for school in schools:
        name = school["name"]
        location = school.get("location", "")
        school_type = school.get("type", "公办")
        years = school.get("years", {})

        # 取最近3年的录取位次，计算平均值
        recent_ranks = []
        recent_scores = []
        for y in [2025, 2024, 2023]:
            ystr = str(y)
            if ystr in years:
                recent_ranks.append(years[ystr]["min_rank"])
                recent_scores.append(years[ystr]["min_score"])
        if not recent_ranks:
            continue

        avg_rank = int(sum(recent_ranks) / len(recent_ranks))
        avg_score = round(sum(recent_scores) / len(recent_scores), 1)

        # 计算录取概率（基于位次比）
        if avg_rank < student_rank * 0.85:
            # 院校比考生难录 → 冲
            prob = max(30, min(50, int(100 * avg_rank / student_rank)))
        elif avg_rank < student_rank * 1.15:
            # 院校与考生接近 → 稳
            prob = max(55, min(85, int(100 * avg_rank / student_rank)))
        else:
            # 院校比考生容易录 → 保
            prob = max(85, min(98, int(100 * student_rank / avg_rank)))

        school_info = {
            "name": name,
            "location": location,
            "type": school_type,
            "tier": "",  # 后面打标签
            "probability": prob,
            "avg_min_rank": avg_rank,
            "avg_min_score": avg_score,
            "years_detail": {
                "2025": years.get("2025"),
                "2024": years.get("2024"),
                "2023": years.get("2023"),
            },
        }

        # 分类
        if avg_rank < student_rank * 0.85:
            chong.append(school_info)
        elif avg_rank < student_rank * 1.15:
            wen.append(school_info)
        else:
            bao.append(school_info)

    # 每个类别取前6所，按概率排序
    chong = sorted(chong, key=lambda x: x["probability"])[:6]
    wen = sorted(wen, key=lambda x: x["probability"], reverse=True)[:6]
    bao = sorted(bao, key=lambda x: x["probability"], reverse=True)[:6]

    # 打标签
    for s in chong:
        s["tier"] = "chong"
    for s in wen:
        s["tier"] = "wen"
    for s in bao:
        s["tier"] = "bao"

    return {"chong": chong, "wen": wen, "bao": bao}


def _default_recommend(req: SchemeRequest) -> dict:
    """降级方案：无真实数据时使用的默认推荐"""
    return {
        "chong": [
            {"name": "郑州航空工业管理学院", "location": "河南省郑州市", "type": "公办", "tier": "chong", "probability": 45, "avg_min_rank": 155000, "avg_min_score": 510},
            {"name": "河南工程学院", "location": "河南省郑州市", "type": "公办", "tier": "chong", "probability": 42, "avg_min_rank": 165000, "avg_min_score": 505},
        ],
        "wen": [
            {"name": "洛阳理工学院", "location": "河南省洛阳市", "type": "公办", "tier": "wen", "probability": 65, "avg_min_rank": 175000, "avg_min_score": 500},
            {"name": "南阳理工学院", "location": "河南省南阳市", "type": "公办", "tier": "wen", "probability": 62, "avg_min_rank": 180000, "avg_min_score": 498},
        ],
        "bao": [
            {"name": "河南工学院", "location": "河南省新乡市", "type": "公办", "tier": "bao", "probability": 88, "avg_min_rank": 200000, "avg_min_score": 487},
            {"name": "郑州工程技术学院", "location": "河南省郑州市", "type": "公办", "tier": "bao", "probability": 90, "avg_min_rank": 205000, "avg_min_score": 484},
        ],
    }


# ========== API 端点 ==========
@router.post("/generate")
async def generate_schemes(req: SchemeRequest):
    """
    生成志愿方案
    根据考生位次 + 院校历年录取位次，智能推荐冲稳保院校
    如果前端没有传 province_rank，后端会自动查一分一段表
    """
    print(f"[Schemes] 收到志愿方案请求：{req.province} {req.year}年 {req.subject_category} {req.score}分")

    # 推荐院校
    recommend = _recommend_schools(req)

    # 统计
    total = len(recommend["chong"]) + len(recommend["wen"]) + len(recommend["bao"])

    return {
        "code": 0,
        "message": "success",
        "data": {
            "student_info": {
                "province": req.province,
                "year": req.year,
                "subject_category": req.subject_category,
                "score": req.score,
                "province_rank": req.province_rank,
            },
            "recommend": recommend,
            "summary": {
                "total_schools": total,
                "chong_count": len(recommend["chong"]),
                "wen_count": len(recommend["wen"]),
                "bao_count": len(recommend["bao"]),
            },
            "data_source": "real" if _school_data else "default",
        }
    }


@router.get("/list")
async def get_schemes():
    """获取志愿方案列表（测试用）"""
    return {"code": 0, "message": "success", "data": "test"}
