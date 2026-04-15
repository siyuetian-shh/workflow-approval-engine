"""
节点合并器 - 检测并合并相同审批人的节点
"""

from typing import List, Dict, Any, Set
from .models import ApprovalNode, Approver, NodeType


class NodeMerger:
    """节点合并器"""
    
    def __init__(self):
        self.merge_stats = {
            'total_merges': 0,
            'merged_nodes': [],
            'original_count': 0,
            'final_count': 0
        }
    
    def merge_serial_nodes(self, nodes: List[ApprovalNode]) -> List[ApprovalNode]:
        """
        合并串行节点中的相同审批人
        
        Args:
            nodes: 串行节点列表
            
        Returns:
            List[ApprovalNode]: 合并后的节点列表
        """
        if len(nodes) <= 1:
            if self.merge_stats['original_count'] == 0:
                self.merge_stats['original_count'] = len(nodes)
                self.merge_stats['final_count'] = len(nodes)
            return nodes
        
        if self.merge_stats['original_count'] == 0:
            self.merge_stats['original_count'] = len(nodes)
        
        approver_groups: Dict[str, List[int]] = {}
        for idx, node in enumerate(nodes):
            if len(node.approvers) == 1:
                approver_id = node.approvers[0].user_id
                if approver_id not in approver_groups:
                    approver_groups[approver_id] = []
                approver_groups[approver_id].append(idx)
        
        merged_indices = set()
        merged_nodes_map = {}
        
        for approver_id, indices in approver_groups.items():
            if len(indices) > 1:
                first_idx = indices[0]
                merged_from = []
                merged_names = []
                merged_scopes = []
                
                for idx in indices:
                    node = nodes[idx]
                    merged_from.append(node.node_id)
                    merged_names.append(node.name)
                    merged_scopes.extend(node.product_scope)
                    merged_indices.add(idx)
                
                merged_node = ApprovalNode(
                    node_id=f"merged_{nodes[first_idx].node_id}",
                    name="+".join(merged_names),
                    approvers=[nodes[first_idx].approvers[0]],
                    merged=True,
                    merged_from=merged_from,
                    product_scope=list(set(merged_scopes))
                )
                merged_nodes_map[first_idx] = merged_node
                self.merge_stats['total_merges'] += 1
                self.merge_stats['merged_nodes'].append(merged_node.node_id)
        
        result_nodes = []
        for idx, node in enumerate(nodes):
            if idx in merged_nodes_map:
                result_nodes.append(merged_nodes_map[idx])
            elif idx not in merged_indices:
                result_nodes.append(node)
        
        self.merge_stats['final_count'] = len(result_nodes)
        return result_nodes
    
    def merge_parallel_branches(self, branches: List[List[ApprovalNode]]) -> List[ApprovalNode]:
        """
        合并并行分支中的相同审批人节点
        
        策略：
        1. 按节点层级分组
        2. 检测同一层级的相同审批人
        3. 合并为单个节点
        
        Args:
            branches: 并行分支列表
            
        Returns:
            List[ApprovalNode]: 合并后的节点列表（串行+并行混合）
        """
        if not branches:
            return []
        
        max_depth = max(len(branch) for branch in branches)
        result_nodes = []
        
        for depth in range(max_depth):
            level_nodes = []
            
            for branch in branches:
                if depth < len(branch):
                    level_nodes.append(branch[depth])
            
            if not level_nodes:
                continue
            
            merged_level = self._merge_nodes_at_level(level_nodes)
            result_nodes.extend(merged_level)
        
        return result_nodes
    
    def _merge_nodes_at_level(self, nodes: List[ApprovalNode]) -> List[ApprovalNode]:
        """
        合并同一层级的节点
        
        Args:
            nodes: 同一层级的节点列表
            
        Returns:
            List[ApprovalNode]: 合并后的节点
        """
        if len(nodes) <= 1:
            return nodes
        
        approver_map: Dict[str, List[ApprovalNode]] = {}
        
        for node in nodes:
            if len(node.approvers) == 1:
                approver_id = node.approvers[0].user_id
                if approver_id not in approver_map:
                    approver_map[approver_id] = []
                approver_map[approver_id].append(node)
        
        merged_nodes = []
        processed_nodes = set()
        
        for approver_id, same_approver_nodes in approver_map.items():
            if len(same_approver_nodes) > 1:
                merged_from = [n.node_id for n in same_approver_nodes]
                merged_names = [n.name for n in same_approver_nodes]
                merged_scopes = []
                for n in same_approver_nodes:
                    merged_scopes.extend(n.product_scope)
                
                merged_node = ApprovalNode(
                    node_id=f"merged_{approver_id}_{len(merged_nodes)}",
                    name="+".join(merged_names),
                    approvers=[same_approver_nodes[0].approvers[0]],
                    merged=True,
                    merged_from=merged_from,
                    product_scope=list(set(merged_scopes))
                )
                merged_nodes.append(merged_node)
                self.merge_stats['total_merges'] += 1
                self.merge_stats['merged_nodes'].append(merged_node.node_id)
                
                for n in same_approver_nodes:
                    processed_nodes.add(n.node_id)
        
        for node in nodes:
            if node.node_id not in processed_nodes:
                merged_nodes.append(node)
        
        return merged_nodes
    
    def merge_workflow(self, workflow: List[ApprovalNode], 
                      has_parallel: bool = False) -> List[ApprovalNode]:
        """
        合并整个工作流
        
        Args:
            workflow: 工作流节点列表
            has_parallel: 是否包含并行节点
            
        Returns:
            List[ApprovalNode]: 合并后的工作流
        """
        self.merge_stats['original_count'] = len(workflow)
        
        if not has_parallel:
            merged = self.merge_serial_nodes(workflow)
        else:
            merged = self.merge_serial_nodes(workflow)
        
        self.merge_stats['final_count'] = len(merged)
        
        return merged
    
    def get_merge_statistics(self) -> Dict[str, Any]:
        """获取合并统计信息"""
        optimization_rate = 0
        if self.merge_stats['original_count'] > 0:
            optimization_rate = (
                (self.merge_stats['original_count'] - self.merge_stats['final_count']) / 
                self.merge_stats['original_count'] * 100
            )
        
        return {
            'total_merges': self.merge_stats['total_merges'],
            'merged_nodes': self.merge_stats['merged_nodes'],
            'original_count': self.merge_stats['original_count'],
            'final_count': self.merge_stats['final_count'],
            'optimization_rate': round(optimization_rate, 2)
        }
    
    def reset_statistics(self):
        """重置统计信息"""
        self.merge_stats = {
            'total_merges': 0,
            'merged_nodes': [],
            'original_count': 0,
            'final_count': 0
        }
