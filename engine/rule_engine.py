"""
规则引擎 - 条件评估和规则应用
"""

from typing import Dict, Any, List
from .models import ApprovalRequest, ApprovalRule


class RuleEngine:
    """规则引擎"""
    
    def __init__(self):
        self.operators = {
            '>': lambda a, b: a > b,
            '>=': lambda a, b: a >= b,
            '<': lambda a, b: a < b,
            '<=': lambda a, b: a <= b,
            '==': lambda a, b: a == b,
            '!=': lambda a, b: a != b,
            'in': lambda a, b: a in b,
            'not_in': lambda a, b: a not in b,
        }
    
    def evaluate_condition(self, condition: Dict[str, Any], 
                          request: ApprovalRequest) -> bool:
        """
        评估条件是否满足
        
        Args:
            condition: 条件配置 {"field": "amount", "operator": ">", "value": 1000}
            request: 审批请求
            
        Returns:
            bool: 条件是否满足
        """
        if not condition:
            return True
        
        field = condition.get('field')
        operator = condition.get('operator')
        expected_value = condition.get('value')
        
        if not field or not operator:
            return True
        
        actual_value = request.get_field(field)
        
        if actual_value is None:
            return False
        
        op_func = self.operators.get(operator)
        if not op_func:
            return False
        
        try:
            return op_func(actual_value, expected_value)
        except Exception:
            return False
    
    def apply_rules(self, rules: List[ApprovalRule], 
                   request: ApprovalRequest) -> List[ApprovalRule]:
        """
        应用规则，返回满足条件的规则列表
        
        Args:
            rules: 规则列表
            request: 审批请求
            
        Returns:
            List[ApprovalRule]: 满足条件的规则
        """
        matched_rules = []
        
        for rule in rules:
            if self.evaluate_condition(rule.condition, request):
                matched_rules.append(rule)
        
        matched_rules.sort(key=lambda r: r.priority, reverse=True)
        return matched_rules
    
    def check_amount_threshold(self, amount: float, threshold: float) -> bool:
        """检查金额是否超过阈值"""
        return amount > threshold
    
    def check_loss_detection(self, profit_margin: float) -> bool:
        """检查是否出现亏损"""
        return profit_margin < 0
    
    def check_days_threshold(self, days: int, threshold: int) -> bool:
        """检查天数是否超过阈值"""
        return days > threshold
    
    def evaluate_complex_condition(self, conditions: List[Dict[str, Any]], 
                                  request: ApprovalRequest, 
                                  logic: str = 'AND') -> bool:
        """
        评估复杂条件（多个条件组合）
        
        Args:
            conditions: 条件列表
            request: 审批请求
            logic: 逻辑关系 'AND' 或 'OR'
            
        Returns:
            bool: 条件是否满足
        """
        results = [self.evaluate_condition(cond, request) for cond in conditions]
        
        if logic == 'AND':
            return all(results)
        elif logic == 'OR':
            return any(results)
        else:
            return False
