"""
审批引擎主入口 - CLI接口
"""

import json
import argparse
from engine import WorkflowEngine


def main():
    parser = argparse.ArgumentParser(description='审批引擎CLI')
    parser.add_argument('--workflow', type=str, required=True, 
                       help='流程类型 (leave/expense/quote/purchase/multi_product)')
    parser.add_argument('--applicant', type=str, required=True, 
                       help='申请人ID')
    parser.add_argument('--data', type=str, 
                       help='申请数据JSON字符串')
    parser.add_argument('--file', type=str, 
                       help='申请数据JSON文件路径')
    
    args = parser.parse_args()
    
    engine = WorkflowEngine('config')
    
    if args.file:
        with open(args.file, 'r', encoding='utf-8') as f:
            data = json.load(f)
    elif args.data:
        data = json.loads(args.data)
    else:
        print("错误: 请提供 --data 或 --file 参数")
        return
    
    request_data = {
        'request_id': 'req_001',
        'workflow_type': args.workflow,
        'applicant': args.applicant,
        'data': data
    }
    
    request = engine.create_request_from_dict(request_data)
    
    result = engine.build_workflow(request)
    
    print(engine.format_workflow_display(result))


if __name__ == '__main__':
    main()
