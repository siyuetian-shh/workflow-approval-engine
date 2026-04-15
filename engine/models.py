"""
数据模型定义
"""

from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional
from enum import Enum
from datetime import datetime


class NodeType(Enum):
    """节点类型"""
    SERIAL = "serial"  # 串行
    PARALLEL = "parallel"  # 并行


class ApprovalStatus(Enum):
    """审批状态"""
    PENDING = "pending"  # 待审批
    APPROVED = "approved"  # 已通过
    REJECTED = "rejected"  # 已拒绝
    IN_PROGRESS = "in_progress"  # 审批中


class ApprovalAction(Enum):
    """审批动作"""
    APPROVE = "approve"  # 批准
    REJECT = "reject"  # 拒绝


class VoteStrategy(Enum):
    """会签策略"""
    ANY = "any"  # 任一通过
    ALL = "all"  # 全部通过


@dataclass
class Approver:
    """审批人"""
    user_id: str
    name: str
    department: Optional[str] = None
    role: Optional[str] = None
    manager: Optional[str] = None
    
    def __eq__(self, other):
        if isinstance(other, Approver):
            return self.user_id == other.user_id
        return False
    
    def __hash__(self):
        return hash(self.user_id)


@dataclass
class ApprovalRule:
    """审批规则"""
    rule_id: str
    condition: Dict[str, Any]  # {"field": "amount", "operator": ">", "value": 1000}
    action: Dict[str, Any]  # {"add_approver": "cfo"} or {"skip_to": "node3"}
    priority: int = 0


@dataclass
class ApprovalNode:
    """审批节点"""
    node_id: str
    name: str
    approvers: List[Approver] = field(default_factory=list)
    node_type: NodeType = NodeType.SERIAL
    vote_strategy: VoteStrategy = VoteStrategy.ANY
    condition: Optional[Dict[str, Any]] = None
    required: bool = True
    merged: bool = False  # 是否为合并节点
    merged_from: List[str] = field(default_factory=list)  # 合并自哪些节点
    product_scope: List[str] = field(default_factory=list)  # 审批范围（产品类别）
    
    def add_approver(self, approver: Approver):
        """添加审批人"""
        if approver not in self.approvers:
            self.approvers.append(approver)
    
    def has_approver(self, approver: Approver) -> bool:
        """检查是否包含某审批人"""
        return approver in self.approvers


@dataclass
class WorkflowDefinition:
    """流程定义"""
    workflow_id: str
    name: str
    nodes: List[Dict[str, Any]] = field(default_factory=list)
    rules: List[ApprovalRule] = field(default_factory=list)
    parallel_by: Optional[str] = None  # 并行依据字段（如 "product_category"）
    product_routes: Optional[Dict[str, Any]] = None  # 产品路由配置
    final_nodes: List[Dict[str, Any]] = field(default_factory=list)  # 最终节点


@dataclass
class Product:
    """产品"""
    name: str
    category: str
    amount: float
    attributes: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ApprovalRequest:
    """审批请求"""
    request_id: str
    workflow_type: str
    applicant: str  # 申请人user_id
    data: Dict[str, Any] = field(default_factory=dict)
    products: List[Product] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.now)
    
    def get_field(self, field_name: str, default=None):
        """获取字段值"""
        return self.data.get(field_name, default)
    
    def has_multiple_products(self) -> bool:
        """是否为多产品申请"""
        return len(self.products) > 0
    
    def get_product_categories(self) -> List[str]:
        """获取产品类别列表"""
        return list(set([p.category for p in self.products]))


@dataclass
class ApprovalHistory:
    """审批历史记录"""
    step: int
    node_id: str
    node_name: str
    approver: Approver
    action: ApprovalAction
    comment: str = ""
    timestamp: datetime = field(default_factory=datetime.now)


@dataclass
class ApprovalResult:
    """审批结果"""
    request: ApprovalRequest
    workflow: List[ApprovalNode] = field(default_factory=list)
    status: ApprovalStatus = ApprovalStatus.PENDING
    current_step: int = 0
    history: List[ApprovalHistory] = field(default_factory=list)
    merge_info: Dict[str, Any] = field(default_factory=dict)  # 合并信息统计
    
    def add_history(self, node: ApprovalNode, approver: Approver, 
                    action: ApprovalAction, comment: str = ""):
        """添加审批历史"""
        history_item = ApprovalHistory(
            step=len(self.history) + 1,
            node_id=node.node_id,
            node_name=node.name,
            approver=approver,
            action=action,
            comment=comment
        )
        self.history.append(history_item)
    
    def get_total_nodes(self) -> int:
        """获取总节点数"""
        return len(self.workflow)
    
    def get_merge_count(self) -> int:
        """获取合并节点数"""
        return sum(1 for node in self.workflow if node.merged)
