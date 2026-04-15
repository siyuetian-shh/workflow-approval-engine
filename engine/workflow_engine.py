"""
流程引擎 - 核心编排引擎
"""

import json
from typing import List, Dict, Any, Optional
from pathlib import Path
from .models import (
    ApprovalRequest, ApprovalNode, ApprovalResult, 
    WorkflowDefinition, Product, ApprovalStatus
)
from .rule_engine import RuleEngine
from .router import Router
from .node_merger import NodeMerger


class WorkflowEngine:
    """流程引擎"""
    
    def __init__(self, config_dir: str):
        """
        初始化流程引擎
        
        Args:
            config_dir: 配置文件目录
        """
        self.config_dir = Path(config_dir)
        self.workflows: Dict[str, WorkflowDefinition] = {}
        self.org_structure: Dict[str, Any] = {}
        
        self._load_org_structure()
        self._load_workflows()
        
        self.rule_engine = RuleEngine()
        self.router = Router(self.org_structure)
        self.node_merger = NodeMerger()
    
    def _load_org_structure(self):
        """加载组织架构配置"""
        org_file = self.config_dir / 'org_structure.json'
        if org_file.exists():
            with open(org_file, 'r', encoding='utf-8') as f:
                self.org_structure = json.load(f)
    
    def _load_workflows(self):
        """加载所有流程模板"""
        workflow_dir = self.config_dir / 'workflows'
        if not workflow_dir.exists():
            return
        
        for workflow_file in workflow_dir.glob('*.json'):
            with open(workflow_file, 'r', encoding='utf-8') as f:
                workflow_data = json.load(f)
                workflow_id = workflow_data.get('workflow_id')
                if workflow_id:
                    self.workflows[workflow_id] = workflow_data
    
    def build_workflow(self, request: ApprovalRequest) -> ApprovalResult:
        """
        构建审批流程
        
        Args:
            request: 审批请求
        
        Returns:
            ApprovalResult: 审批结果（包含完整流程）
        """
        workflow_template = self.workflows.get(request.workflow_type)
        if not workflow_template:
            raise ValueError(f"未找到流程模板: {request.workflow_type}")
        
        self.node_merger.reset_statistics()
        
        if request.has_multiple_products() and workflow_template.get('parallel_by'):
            nodes = self._build_parallel_workflow(request, workflow_template)
        else:
            nodes = self._build_serial_workflow(request, workflow_template)
        
        result = ApprovalResult(
            request=request,
            workflow=nodes,
            status=ApprovalStatus.PENDING
        )
        
        merge_stats = self.node_merger.get_merge_statistics()
        result.merge_info = merge_stats
        
        return result
    
    def _build_serial_workflow(self, request: ApprovalRequest, 
                               workflow_template: Dict[str, Any]) -> List[ApprovalNode]:
        """
        构建串行审批流程
        
        Args:
            request: 审批请求
            workflow_template: 流程模板
        
        Returns:
            List[ApprovalNode]: 审批节点列表
        """
        nodes = []
        node_configs = workflow_template.get('nodes', [])
        
        for idx, node_config in enumerate(node_configs):
            condition = node_config.get('condition')
            if condition and not self.rule_engine.evaluate_condition(condition, request):
                continue
            
            node_id = node_config.get('id', f"node_{idx + 1}")
            node_name = node_config.get('name', f"节点{idx + 1}")
            
            approver = self.router._resolve_approver(node_config, request.applicant)
            
            if approver:
                node = ApprovalNode(
                    node_id=node_id,
                    name=node_name,
                    approvers=[approver],
                    required=node_config.get('required', True)
                )
                nodes.append(node)
        
        merged_nodes = self.node_merger.merge_serial_nodes(nodes)
        
        return merged_nodes
    
    def _build_parallel_workflow(self, request: ApprovalRequest, 
                                 workflow_template: Dict[str, Any]) -> List[ApprovalNode]:
        """
        构建并行审批流程（多产品场景）
        
        Args:
            request: 审批请求
            workflow_template: 流程模板
        
        Returns:
            List[ApprovalNode]: 审批节点列表（包含并行和合并节点）
        """
        product_routes = workflow_template.get('product_routes', {})
        
        branches = self.router.build_parallel_branches(request, product_routes)
        
        merged_nodes = self.node_merger.merge_parallel_branches(branches)
        
        final_nodes_config = workflow_template.get('final_nodes', [])
        for idx, node_config in enumerate(final_nodes_config):
            approver = self.router._resolve_approver(node_config, request.applicant)
            if approver:
                node = ApprovalNode(
                    node_id=f"final_node_{idx + 1}",
                    name=node_config.get('name', approver.name),
                    approvers=[approver],
                    product_scope=request.get_product_categories()
                )
                merged_nodes.append(node)
        
        final_merged = self.node_merger.merge_serial_nodes(merged_nodes)
        
        return final_merged
    
    def create_request_from_dict(self, data: Dict[str, Any]) -> ApprovalRequest:
        """
        从字典创建审批请求
        
        Args:
            data: 请求数据
        
        Returns:
            ApprovalRequest: 审批请求对象
        """
        products = []
        if 'products' in data.get('data', {}):
            for p in data['data']['products']:
                product = Product(
                    name=p.get('name'),
                    category=p.get('category'),
                    amount=p.get('amount', 0),
                    attributes=p.get('attributes', {})
                )
                products.append(product)
        
        request = ApprovalRequest(
            request_id=data.get('request_id', 'req_001'),
            workflow_type=data.get('workflow_type'),
            applicant=data.get('applicant'),
            data=data.get('data', {}),
            products=products
        )
        
        return request
    
    def format_workflow_display(self, result: ApprovalResult) -> str:
        """
        格式化显示审批流程
        
        Args:
            result: 审批结果
        
        Returns:
            str: 格式化的流程显示
        """
        lines = []
        lines.append("=" * 60)
        lines.append(f"审批流程: {result.request.workflow_type}")
        lines.append(f"申请人: {result.request.applicant}")
        lines.append("=" * 60)
        
        for idx, node in enumerate(result.workflow):
            prefix = f"节点{idx + 1}"
            approver_names = ", ".join([a.name for a in node.approvers])
            
            if node.merged:
                lines.append(f"{prefix}: {node.name} ({approver_names}) [已合并]")
                lines.append(f"  合并自: {', '.join(node.merged_from)}")
            else:
                lines.append(f"{prefix}: {node.name} ({approver_names})")
            
            if node.product_scope:
                lines.append(f"  审批范围: {', '.join(node.product_scope)}")
        
        lines.append("-" * 60)
        merge_info = result.merge_info
        lines.append(f"合并统计:")
        lines.append(f"  原始节点数: {merge_info.get('original_count', 0)}")
        lines.append(f"  合并后节点数: {merge_info.get('final_count', 0)}")
        lines.append(f"  合并节点数: {merge_info.get('total_merges', 0)}")
        lines.append(f"  优化率: {merge_info.get('optimization_rate', 0)}%")
        lines.append("=" * 60)
        
        return "\n".join(lines)
