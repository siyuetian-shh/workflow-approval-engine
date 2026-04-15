"""
测试脚本 - 运行审批引擎测试用例
"""

import json
import argparse
from pathlib import Path
from engine import WorkflowEngine, Executor


class TestRunner:
    """测试运行器"""
    
    def __init__(self, config_dir: str = 'config'):
        self.config_dir = config_dir
        self.engine = WorkflowEngine(config_dir)
        self.executor = Executor()
        self.test_results = []
    
    def run_test_case(self, case_file: str) -> dict:
        """运行单个测试用例"""
        case_path = Path('test_cases') / case_file
        
        if not case_path.exists():
            return {
                'case_name': case_file,
                'status': 'FAILED',
                'error': f'测试用例文件不存在: {case_file}'
            }
        
        with open(case_path, 'r', encoding='utf-8') as f:
            test_case = json.load(f)
        
        test_type = test_case.get('test_type')
        
        if test_type == 'flow_validation':
            return self._run_flow_validation(test_case)
        elif test_type == 'full_simulation':
            return self._run_full_simulation(test_case)
        else:
            return {
                'case_name': test_case.get('case_name', 'Unknown'),
                'status': 'FAILED',
                'error': f'未知的测试类型: {test_type}'
            }
    
    def _run_flow_validation(self, test_case: dict) -> dict:
        """运行流程验证测试"""
        case_name = test_case.get('case_name')
        
        try:
            request = self.engine.create_request_from_dict({
                'request_id': 'test_req',
                'workflow_type': test_case.get('workflow_type'),
                'applicant': test_case.get('applicant'),
                'data': test_case.get('data', {})
            })
            
            result = self.engine.build_workflow(request)
            
            expected_merge_count = test_case.get('expected_merge_count')
            actual_merge_count = result.get_merge_count()
            
            merge_check_passed = True
            if expected_merge_count is not None:
                merge_check_passed = (actual_merge_count == expected_merge_count)
            
            expected_flow = test_case.get('expected_flow', [])
            flow_check_passed = True
            flow_details = []
            
            if expected_flow:
                if len(result.workflow) != len(expected_flow):
                    flow_check_passed = False
                    flow_details.append(
                        f"节点数量不匹配: 期望{len(expected_flow)}, 实际{len(result.workflow)}"
                    )
                else:
                    for idx, (expected, actual_node) in enumerate(zip(expected_flow, result.workflow)):
                        expected_approver = expected.get('approver')
                        actual_approver = actual_node.approvers[0].name if actual_node.approvers else None
                        
                        if expected_approver and actual_approver != expected_approver:
                            flow_check_passed = False
                            flow_details.append(
                                f"节点{idx+1}审批人不匹配: 期望{expected_approver}, 实际{actual_approver}"
                            )
            
            status = 'PASSED' if (merge_check_passed and flow_check_passed) else 'FAILED'
            
            return {
                'case_name': case_name,
                'status': status,
                'workflow': result,
                'merge_check': merge_check_passed,
                'flow_check': flow_check_passed,
                'flow_details': flow_details,
                'expected_merge_count': expected_merge_count,
                'actual_merge_count': actual_merge_count
            }
        
        except Exception as e:
            return {
                'case_name': case_name,
                'status': 'FAILED',
                'error': str(e)
            }
    
    def _run_full_simulation(self, test_case: dict) -> dict:
        """运行完整流程模拟测试"""
        case_name = test_case.get('case_name')
        
        try:
            request = self.engine.create_request_from_dict({
                'request_id': 'test_req',
                'workflow_type': test_case.get('workflow_type'),
                'applicant': test_case.get('applicant'),
                'data': test_case.get('data', {})
            })
            
            result = self.engine.build_workflow(request)
            
            approval_actions = test_case.get('approval_actions', [])
            result = self.executor.execute_approval(result, approval_actions)
            
            expected_status = test_case.get('expected_final_status')
            actual_status = result.status.value
            
            status_check = (actual_status == expected_status)
            
            expected_steps = test_case.get('expected_total_steps')
            actual_steps = len(result.history)
            
            steps_check = True
            if expected_steps is not None:
                steps_check = (actual_steps == expected_steps)
            
            status = 'PASSED' if (status_check and steps_check) else 'FAILED'
            
            return {
                'case_name': case_name,
                'status': status,
                'workflow': result,
                'status_check': status_check,
                'steps_check': steps_check,
                'expected_status': expected_status,
                'actual_status': actual_status,
                'expected_steps': expected_steps,
                'actual_steps': actual_steps
            }
        
        except Exception as e:
            return {
                'case_name': case_name,
                'status': 'FAILED',
                'error': str(e)
            }
    
    def run_all_tests(self) -> list:
        """运行所有测试用例"""
        test_cases_dir = Path('test_cases')
        test_files = sorted(test_cases_dir.glob('*.json'))
        
        results = []
        for test_file in test_files:
            result = self.run_test_case(test_file.name)
            results.append(result)
        
        return results
    
    def print_result(self, result: dict, verbose: bool = False):
        """打印测试结果"""
        print("\n" + "=" * 80)
        print(f"测试用例: {result['case_name']}")
        print(f"状态: {result['status']}")
        print("=" * 80)
        
        if 'error' in result:
            print(f"❌ 错误: {result['error']}")
            return
        
        if 'workflow' in result:
            workflow_result = result['workflow']
            print(f"\n申请人: {workflow_result.request.applicant}")
            print(f"流程类型: {workflow_result.request.workflow_type}")
            print(f"申请数据: {workflow_result.request.data}")
            
            print(f"\n生成的审批流程 ({len(workflow_result.workflow)}个节点):")
            print("-" * 80)
            
            for idx, node in enumerate(workflow_result.workflow):
                approver_names = ", ".join([a.name for a in node.approvers])
                merge_flag = " [已合并]" if node.merged else ""
                print(f"  节点{idx+1}: {node.name} ({approver_names}){merge_flag}")
                
                if verbose and node.merged:
                    print(f"    合并自: {', '.join(node.merged_from)}")
                if verbose and node.product_scope:
                    print(f"    审批范围: {', '.join(node.product_scope)}")
            
            print("-" * 80)
            merge_info = workflow_result.merge_info
            print(f"合并统计:")
            print(f"  原始节点数: {merge_info.get('original_count', 0)}")
            print(f"  合并后节点数: {merge_info.get('final_count', 0)}")
            print(f"  合并节点数: {merge_info.get('total_merges', 0)}")
            print(f"  优化率: {merge_info.get('optimization_rate', 0)}%")
        
        if 'merge_check' in result:
            merge_status = "✅" if result['merge_check'] else "❌"
            print(f"\n{merge_status} 合并检查: 期望{result.get('expected_merge_count')}, 实际{result.get('actual_merge_count')}")
        
        if 'flow_check' in result:
            flow_status = "✅" if result['flow_check'] else "❌"
            print(f"{flow_status} 流程检查")
            if result.get('flow_details'):
                for detail in result['flow_details']:
                    print(f"  - {detail}")
        
        if 'status_check' in result:
            status_check_status = "✅" if result['status_check'] else "❌"
            print(f"\n{status_check_status} 状态检查: 期望{result.get('expected_status')}, 实际{result.get('actual_status')}")
        
        if 'steps_check' in result:
            steps_check_status = "✅" if result['steps_check'] else "❌"
            print(f"{steps_check_status} 步骤检查: 期望{result.get('expected_steps')}, 实际{result.get('actual_steps')}")
        
        if 'workflow' in result and result.get('workflow').history:
            print(f"\n审批历史:")
            for history in result['workflow'].history:
                print(f"  步骤{history.step}: {history.approver.name} - {history.action.value} - {history.comment}")
        
        final_status = "✅ 通过" if result['status'] == 'PASSED' else "❌ 失败"
        print(f"\n{final_status}")
        print("=" * 80)
    
    def print_summary(self, results: list):
        """打印测试摘要"""
        total = len(results)
        passed = sum(1 for r in results if r['status'] == 'PASSED')
        failed = total - passed
        
        print("\n" + "=" * 80)
        print("测试摘要")
        print("=" * 80)
        print(f"总计: {total}")
        print(f"通过: {passed}")
        print(f"失败: {failed}")
        print(f"通过率: {(passed/total*100) if total > 0 else 0:.1f}%")
        print("=" * 80)


def main():
    parser = argparse.ArgumentParser(description='审批引擎测试脚本')
    parser.add_argument('--case', type=str, help='测试用例文件名 (如 1_leave_basic.json) 或 "all" 运行所有测试')
    parser.add_argument('--verbose', action='store_true', help='显示详细信息')
    
    args = parser.parse_args()
    
    runner = TestRunner()
    
    if not args.case:
        print("请指定测试用例: --case <文件名> 或 --case all")
        print("\n示例:")
        print("  python test.py --case 1_leave_basic.json")
        print("  python test.py --case all")
        print("  python test.py --case 5_parallel_products.json --verbose")
        return
    
    if args.case.lower() == 'all':
        results = runner.run_all_tests()
        for result in results:
            runner.print_result(result, args.verbose)
        runner.print_summary(results)
    else:
        result = runner.run_test_case(args.case)
        runner.print_result(result, args.verbose)


if __name__ == '__main__':
    main()
