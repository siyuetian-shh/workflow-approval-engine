# 可配置审批引擎

基于Python实现的本地运行审批引擎，支持串行/并行流程、智能路由、节点合并等高级特性。

## 功能特性

- ✅ **多种审批场景**：请假、报销、报价、采购、多产品组合
- ✅ **智能路由**：根据产品类型自动分配审批人，避免无关路由
- ✅ **节点合并**：自动检测并合并相同审批人的节点（跨分支合并）
- ✅ **并行审批**：支持多产品并行审批流程
- ✅ **规则引擎**：基于条件的动态流程路由（金额分级、亏损检测等）
- ✅ **会签策略**：任一审批人通过即可
- ✅ **超时代理**：自动提交给直属上级
- ✅ **无状态运行**：无需持久化，每次运行独立

## 项目结构

```
project/
├── main.py                      # 主入口CLI
├── test.py                      # 测试脚本
├── config/
│   ├── workflows/               # 流程模板
│   │   ├── leave.json          # 请假审批
│   │   ├── expense.json        # 报销审批
│   │   ├── quote.json          # 报价审批
│   │   ├── purchase.json       # 采购审批
│   │   └── multi_product.json  # 多产品审批
│   └── org_structure.json      # 组织架构
├── test_cases/                  # 测试用例
│   ├── 1_leave_basic.json
│   ├── 2_expense_amount.json
│   ├── 3_quote_loss.json
│   ├── 4_node_merge.json
│   ├── 5_parallel_products.json
│   ├── 6_cross_department.json
│   ├── 7_leave_long.json
│   ├── 8_complex_merge.json
│   └── 9_full_process.json
└── engine/                      # 引擎核心
    ├── models.py               # 数据模型
    ├── workflow_engine.py      # 流程引擎
    ├── rule_engine.py          # 规则引擎
    ├── router.py               # 智能路由器
    ├── node_merger.py          # 节点合并器
    └── executor.py             # 审批执行器
```

## 快速开始

### 运行测试用例

```bash
# 运行单个测试用例
python test.py --case 1_leave_basic.json

# 运行所有测试用例
python test.py --case all

# 显示详细信息
python test.py --case 5_parallel_products.json --verbose
```

### 使用主入口

```bash
# 基础请假审批
python main.py --workflow leave --applicant user001 --data "{\"days\": 2, \"reason\": \"个人事务\"}"

# 报销审批
python main.py --workflow expense --applicant user001 --data "{\"amount\": 8000, \"category\": \"差旅费\"}"

# 使用JSON文件
python main.py --workflow expense --applicant user001 --file data.json
```

## 测试用例说明

### 方案A：流程路由验证

验证生成的审批流程是否符合预期，包括节点数量、审批人、合并情况等。

- **1_leave_basic.json**：基础请假（3天以内仅需直属领导）
- **2_expense_amount.json**：报销金额分级路由
- **3_quote_loss.json**：报价亏损检测提升审批级别
- **4_node_merge.json**：相同审批人节点自动合并
- **5_parallel_products.json**：多产品并行审批+跨分支合并
- **6_cross_department.json**：跨部门协同审批
- **7_leave_long.json**：长期请假（超过7天需要HR和CFO）
- **8_complex_merge.json**：复杂合并场景

### 方案B：完整流程模拟

模拟完整审批过程，包括审批动作和最终状态验证。

- **9_full_process.json**：完整报销审批流程模拟

## 核心功能演示

### 1. 节点合并

当同一审批人在多个节点出现时，自动合并为一次审批：

```
原始流程：
  节点1: 直属领导审批 (李四)
  节点2: 财务审批 (王五)
  节点3: 部门总监审批 (李四)

合并后：
  节点1: 直属领导审批+部门总监审批 (李四) [已合并]
  节点2: 财务审批 (王五)
```

### 2. 并行产品审批

多产品申请自动按类别并行路由：

```
申请：笔记本电脑(IT) + 办公桌椅(Office) + 宣传物料(Marketing)

并行分支：
  ├─ IT产品: IT主管 → IT总监
  ├─ Office产品: 行政主管 → 行政总监
  └─ Marketing产品: 市场主管 → 市场总监

跨分支合并：
  └─ 财务总监 (合并自3个分支)
```

### 3. 规则驱动路由

基于业务规则动态调整审批流程：

```
报价审批：
  - 亏损率 < 0：需要财务总监审批
  - 亏损率 < -10%：需要CFO审批
  - 亏损率 < -20%：需要CEO审批
```

## 配置说明

### 组织架构配置

`config/org_structure.json` 定义用户、部门、角色：

```json
{
  "users": {
    "user001": {
      "name": "张三",
      "department": "IT",
      "role": "manager",
      "manager": "user002"
    }
  },
  "departments": {
    "IT": {
      "manager": "user001",
      "director": "user002"
    }
  },
  "roles": {
    "cfo": "user010"
  }
}
```

### 流程模板配置

`config/workflows/*.json` 定义审批流程：

```json
{
  "workflow_id": "expense",
  "name": "报销审批",
  "nodes": [
    {
      "id": "node1",
      "name": "直属领导审批",
      "approver_type": "direct_manager",
      "required": true
    },
    {
      "id": "node2",
      "name": "财务审批",
      "approver_type": "role",
      "approver_role": "finance_manager",
      "condition": {
        "field": "amount",
        "operator": ">",
        "value": 500
      }
    }
  ]
}
```

## 技术架构

### 核心模块

1. **WorkflowEngine**：流程编排引擎，负责加载配置、构建流程
2. **RuleEngine**：规则评估引擎，支持条件判断
3. **Router**：智能路由器，根据产品类型和业务规则路由审批人
4. **NodeMerger**：节点合并器，检测并合并相同审批人
5. **Executor**：审批执行器，模拟审批流程执行

### 数据模型

- **ApprovalRequest**：审批请求
- **ApprovalNode**：审批节点
- **ApprovalResult**：审批结果
- **Approver**：审批人
- **Product**：产品

## 扩展指南

### 添加新的审批场景

1. 在 `config/workflows/` 创建新的流程模板JSON
2. 在 `test_cases/` 创建测试用例
3. 运行测试验证

### 自定义规则

在流程模板中添加条件：

```json
{
  "condition": {
    "field": "amount",
    "operator": ">",
    "value": 10000
  }
}
```

支持的操作符：`>`, `>=`, `<`, `<=`, `==`, `!=`, `in`, `not_in`

## 许可证

MIT License
