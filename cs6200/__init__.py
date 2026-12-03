"""Digital China (神州数码) CS6200 交换机 CLI 模拟器。

模块划分:
    engine.py   —— CLI 有限状态机：词法解析、视图栈、命令匹配
    handlers.py —— 命令语义处理：状态树更新、校验、show 回显
    cli.py      —— 交互式终端入口（prompt_toolkit）
"""
