"""
Pydantic Schemas - 请求/响应模型
"""
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime
from enum import Enum


# ============================================
# 通用响应模型
# ============================================

class ResponseBase(BaseModel):
    """基础响应模型"""
    code: int = 0
    message: str = "success"
    data: Optional[Any] = None
    meta: Optional[Dict[str, Any]] = None


# ============================================
# AI方案生成相关（新增）
# ============================================

class SchemeTier(str, Enum):
    """方案梯度"""
    CHONG = "chong"  # 冲刺
    WEN = "wen"        # 稳妥
    BAO = "bao"        # 保底


class UserProfileAI(BaseModel):
    """用户档案（AI生成用）"""
    score: int = Field(..., description="高考分数", example=650)
    rank: int = Field(..., description="全省排名", example=1500)
    province: str = Field(..., description="省份", example="北京")
    subject_type: str = Field(..., description="选科组合", example="物理+化学+生物")
    preferred_regions: Optional[List[str]] = Field(None, description="偏好地区")
    preferred_uni_types: Optional[List[str]] = Field(None, description="偏好院校类型")
    preferred_majors: Optional[List[str]] = Field(None, description="偏好专业")


class SchoolInfo(BaseModel):
    """院校信息"""
    id: str = Field(..., description="院校ID")
    name: str = Field(..., description="院校名称")
    code: str = Field(..., description="院校代码")
    type: str = Field(..., description="院校类型（985/211/双一流等）")
    location: str = Field(..., description="所在地")
    features: List[str] = Field(default=[], description="院校特色")
    plan_2024: int = Field(..., description="2024年招生计划")
    min_rank_2023: int = Field(..., description="2023年最低录取排名")
    min_rank_2022: int = Field(..., description="2022年最低录取排名")
    min_rank_2021: int = Field(..., description="2021年最低录取排名")


class MajorInfo(BaseModel):
    """专业信息"""
    id: str = Field(..., description="专业ID")
    name: str = Field(..., description="专业名称")
    code: str = Field(..., description="专业代码")
    category: str = Field(..., description="学科门类")
    duration: int = Field(..., description="学制（年）")
    degree: str = Field(..., description="授予学位")
    plan_2024: int = Field(..., description="2024年招生计划")
    min_rank_2023: int = Field(..., description="2023年最低录取排名")
    min_rank_2022: int = Field(..., description="2022年最低录取排名")
    min_rank_2021: int = Field(..., description="2021年最低录取排名")
    employment_direction: List[str] = Field(default=[], description="就业方向")


class SchemeItemAI(BaseModel):
    """单个志愿方案（AI生成）"""
    id: str = Field(..., description="方案ID")
    tier: SchemeTier = Field(..., description="梯度（冲刺/稳妥/保底）")
    probability: int = Field(..., description="录取概率（%）", ge=0, le=100)
    school: SchoolInfo = Field(..., description="院校信息")
    major: MajorInfo = Field(..., description="专业信息")
    reason: str = Field(..., description="推荐理由")


class SchemeOverviewAI(BaseModel):
    """方案概览（AI生成）"""
    total_count: int = Field(..., description="总方案数")
    chong_count: int = Field(..., description="冲刺方案数")
    wen_count: int = Field(..., description="稳妥方案数")
    bao_count: int = Field(..., description="保底方案数")
    estimated_admission_probability: int = Field(..., description="预计录取概率（%）")


class SchemeGenerateRequest(BaseModel):
    """方案生成请求"""
    user_profile: UserProfileAI = Field(..., description="用户档案信息")


class SchemeGenerateResponse(BaseModel):
    """方案生成响应"""
    success: bool = Field(..., description="是否成功")
    data: Dict[str, Any] = Field(..., description="生成的方案数据")
    message: str = Field(..., description="返回消息")


class SchemeValidationRequest(BaseModel):
    """方案校验请求"""
    user_profile: UserProfileAI = Field(..., description="用户档案信息")
    schemes: List[SchemeItemAI] = Field(..., description="志愿方案列表")


class SchemeValidationResponse(BaseModel):
    """方案校验响应"""
    success: bool = Field(..., description="是否成功")
    data: Dict[str, Any] = Field(..., description="校验结果")
    message: str = Field(..., description="返回消息")


# ============================================
# 排名相关（原有）
# ============================================

class RankQueryRequest(BaseModel):
    """排名查询请求"""
    province: str = Field(..., description="省份")
    year: int = Field(..., description="年份")
    subject_category: str = Field(..., description="科目类别（物理类/历史类）")
    score: int = Field(..., description="高考分数")


class SchoolPreview(BaseModel):
    """院校预览"""
    name: str
    probability: int = Field(..., description="录取概率 0-100")
    tier: str = Field(..., description="chong/wen/bao")


class RankQueryResponse(BaseModel):
    """排名查询响应"""
    score: int
    province: str
    subject_category: str
    rank: int = Field(..., description="一分一段排名")
    same_score_count: int = Field(..., description="同分人数")
    reachable_range: Dict[str, str]
    sample_schools: List[SchoolPreview]


# ============================================
# 志愿方案相关（原有，已废弃，保留兼容）
# ============================================

class SchemeReason(BaseModel):
    """推荐理由"""
    text: str
    type: str = Field(..., description="danger/warning/success/info")


class SchemeItem(BaseModel):
    """志愿方案条目"""
    id: str
    school_name: str
    major_name: str
    probability: int = Field(..., description="录取概率 0-100")
    tier: str = Field(..., description="chong/wen/bao")
    reasons: List[SchemeReason]


class SchemeOverview(BaseModel):
    """方案概览"""
    score_utilization: int
    total_count: int
    chong_count: int
    wen_count: int
    bao_count: int


class SchemeResponse(BaseModel):
    """方案响应"""
    overview: SchemeOverview
    schemes: List[SchemeItem]


# ============================================
# 方案校验相关（原有）
# ============================================

class CheckItem(BaseModel):
    """校验检查项"""
    id: str
    title: str
    description: str
    status: str = Field(..., description="pass/warning/fail")


class SchemeValidateResponse(BaseModel):
    """方案校验响应"""
    checks: List[CheckItem]


# ============================================
# 用户相关（原有）
# ============================================

class UserProfile(BaseModel):
    """用户资料"""
    name: str
    cohort: str
    province: str
    subject_category: str
    stats: Dict[str, Any]


class SavedScheme(BaseModel):
    """已保存方案"""
    id: int
    date: str
    desc: str
    count: int
    score_utilization: int
    rating: str


class ExportRecord(BaseModel):
    """导出记录"""
    id: int
    name: str
    date: str
    size: str
    format: str


class MenuItem(BaseModel):
    """菜单项"""
    key: str
    label: str
    extra: str
    icon: str


class ProfileResponse(BaseModel):
    """用户资料响应"""
    profile: UserProfile
    saved_schemes: List[SavedScheme]
    export_records: List[ExportRecord]
    menu_items: List[MenuItem]
