"""
智能路由器 - 根据产品类型和业务规则路由审批流程
"""

from typing import List, Dict, Any, Optional
from .models import ApprovalRequest, ApprovalNode, Approver, NodeType, Product


class Router:
    """智能路由器"""
    
    def __init__(self, org_structure: Dict[str, Any]):
        """
        初始化路由器
        
        Args:
            org_structure: 组织架构配置
        """
        self.org_structure = org_structure
        self.users = org_structure.get('users', {})
        self.departments = org_structure.get('departments', {})
        self.roles = org_structure.get('roles', {})
    
    def get_approver(self, user_id: str) -> Optional[Approver]:
        """获取审批人对象"""
        user_info = self.users.get(user_id)
        if not user_info:
            return None
        
        return Approver(
            user_id=user_id,
            name=user_info.get('name'),
            department=user_info.get('department'),
            role=user_info.get('role'),
            manager=user_info.get('manager')
        )
    
    def get_direct_manager(self, user_id: str) -> Optional[Approver]:
        """获取直属领导"""
        user_info = self.users.get(user_id)
        if not user_info:
            return None
        
        manager_id = user_info.get('manager')
        if not manager_id:
            return None
        
        return self.get_approver(manager_id)
    
    def get_department_manager(self, department: str) -> Optional[Approver]:
        """获取部门经理"""
        dept_info = self.departments.get(department)
        if not dept_info:
            return None
        
        manager_id = dept_info.get('manager')
        if not manager_id:
            return None
        
        return self.get_approver(manager_id)
    
    def get_department_director(self, department: str) -> Optional[Approver]:
        """获取部门总监"""
        dept_info = self.departments.get(department)
        if not dept_info:
            return None
        
        director_id = dept_info.get('director')
        if not director_id:
            return None
        
        return self.get_approver(director_id)
    
    def get_role_approver(self, role: str) -> Optional[Approver]:
        """根据角色获取审批人"""
        user_id = self.roles.get(role)
        if not user_id:
            return None
        
        return self.get_approver(user_id)
    
    def route_by_product_category(self, products: List[Product], 
                                  product_routes: Dict[str, Any]) -> Dict[str, List[Product]]:
        """
        按产品类别分组路由
        
        Args:
            products: 产品列表
            product_routes: 产品路由配置
            
        Returns:
            Dict[str, List[Product]]: 按类别分组的产品
        """
        grouped_products = {}
        
        for product in products:
            category = product.category
            if category not in grouped_products:
                grouped_products[category] = []
            grouped_products[category].append(product)
        
        return grouped_products
    
    def build_parallel_branches(self, request: ApprovalRequest, 
                               product_routes: Dict[str, Any]) -> List[List[ApprovalNode]]:
        """
        为多产品申请构建并行审批分支
        
        Args:
            request: 审批请求
            product_routes: 产品路由配置
            
        Returns:
            List[List[ApprovalNode]]: 并行分支列表
        """
        if not request.has_multiple_products():
            return []
        
        grouped_products = self.route_by_product_category(
            request.products, product_routes
        )
        
        branches = []
        
        for category, products in grouped_products.items():
            route_config = product_routes.get(category)
            if not route_config:
                continue
            
            branch_nodes = []
            nodes_config = route_config.get('nodes', [])
            
            for idx, node_config in enumerate(nodes_config):
                node_id = f"{category}_node_{idx + 1}"
                approver = self._resolve_approver(node_config, request.applicant)
                
                if approver:
                    node = ApprovalNode(
                        node_id=node_id,
                        name=f"{category}_{node_config.get('name', approver.name)}",
                        approvers=[approver],
                        product_scope=[category]
                    )
                    branch_nodes.append(node)
            
            if branch_nodes:
                branches.append(branch_nodes)
        
        return branches
    
    def _resolve_approver(self, node_config: Dict[str, Any], 
                         applicant_id: str) -> Optional[Approver]:
        """
        解析节点配置，获取审批人
        
        Args:
            node_config: 节点配置
            applicant_id: 申请人ID
            
        Returns:
            Optional[Approver]: 审批人
        """
        approver_type = node_config.get('approver_type')
        
        if approver_type == 'direct_manager':
            return self.get_direct_manager(applicant_id)
        
        elif approver_type == 'department_manager':
            department = node_config.get('department')
            if department:
                return self.get_department_manager(department)
            else:
                user_info = self.users.get(applicant_id)
                if user_info:
                    return self.get_department_manager(user_info.get('department'))
        
        elif approver_type == 'department_director':
            department = node_config.get('department')
            if department:
                return self.get_department_director(department)
            else:
                user_info = self.users.get(applicant_id)
                if user_info:
                    return self.get_department_director(user_info.get('department'))
        
        elif approver_type == 'role':
            role = node_config.get('approver_role')
            if role:
                return self.get_role_approver(role)
        
        elif approver_type == 'user':
            user_id = node_config.get('user_id')
            if user_id:
                return self.get_approver(user_id)
        
        return None
    
    def get_delegate_approver(self, approver: Approver) -> Optional[Approver]:
        """
        获取代理审批人（超时场景）
        
        Args:
            approver: 原审批人
            
        Returns:
            Optional[Approver]: 代理审批人（通常是上级）
        """
        if approver.manager:
            return self.get_approver(approver.manager)
        return None
