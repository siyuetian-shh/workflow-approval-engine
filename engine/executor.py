"""
审批执行器 - 模拟审批流程执行
"""

from typing import List, Dict, Any, Optional
from .models import (
    ApprovalRequest, ApprovalNode, ApprovalResult, 
    ApprovalStatus, ApprovalAction, Approver
)


class Executor:
    """审批执行器"""
    
    def __init__(self):
        pass
    
    def execute_approval(self, result: ApprovalResult, 
                        approval_actions: List[Dict[str, Any]]) -> ApprovalResult:
        """
        执行审批流程
        
        Args:
            result: 审批结果对象
            approval_actions: 审批动作列表
                [{"step": 1, "approver": "user001", "action": "approve", "comment": "同意"}]
        
        Returns:
            ApprovalResult: 更新后的审批结果
        """
        result.status = ApprovalStatus.IN_PROGRESS
        
        for action_config in approval_actions:
            step = action_config.get('step', 0)
            approver_id = action_config.get('approver')
            action_str = action_config.get('action', 'approve')
            comment = action_config.get('comment', '')
            
            if step > len(result.workflow):
                break
            
            node = result.workflow[step - 1]
            
            approver = self._find_approver(node, approver_id)
            if not approver:
                continue
            
            action = ApprovalAction.APPROVE if action_str == 'approve' else ApprovalAction.REJECT
            
            result.add_history(node, approver, action, comment)
            
            if action == ApprovalAction.REJECT:
                result.status = ApprovalStatus.REJECTED
                return result
            
            result.current_step = step
        
        if result.current_step >= len(result.workflow):
            result.status = ApprovalStatus.APPROVED
        else:
            result.status = ApprovalStatus.IN_PROGRESS
        
        return result
    
    def _find_approver(self, node: ApprovalNode, approver_id: str) -> Optional[Approver]:
        """在节点中查找审批人"""
        for approver in node.approvers:
            if approver.user_id == approver_id:
                return approver
        return None
    
    def simulate_auto_approval(self, result: ApprovalResult, 
                              auto_approve: bool = True) -> ApprovalResult:
        """
        模拟自动审批（所有节点自动通过）
        
        Args:
            result: 审批结果对象
            auto_approve: 是否自动批准
        
        Returns:
            ApprovalResult: 更新后的审批结果
        """
        result.status = ApprovalStatus.IN_PROGRESS
        
        for idx, node in enumerate(result.workflow):
            if node.approvers:
                approver = node.approvers[0]
                action = ApprovalAction.APPROVE if auto_approve else ApprovalAction.REJECT
                
                result.add_history(node, approver, action, "自动审批")
                
                if action == ApprovalAction.REJECT:
                    result.status = ApprovalStatus.REJECTED
                    return result
                
                result.current_step = idx + 1
        
        result.status = ApprovalStatus.APPROVED
        return result
    
    def get_current_approvers(self, result: ApprovalResult) -> List[Approver]:
        """
        获取当前待审批人
        
        Args:
            result: 审批结果对象
        
        Returns:
            List[Approver]: 当前待审批人列表
        """
        if result.current_step >= len(result.workflow):
            return []
        
        current_node = result.workflow[result.current_step]
        return current_node.approvers
    
    def is_completed(self, result: ApprovalResult) -> bool:
        """判断审批是否完成"""
        return result.status in [ApprovalStatus.APPROVED, ApprovalStatus.REJECTED]
