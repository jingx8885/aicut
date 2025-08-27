from __future__ import annotations

# 新的面向对象接口入口
from aicut.app import main as app_main

# 向后兼容：保留原有CLI接口
from aicut.cli import main as cli_main


def main():
    """主入口：使用新的面向对象架构"""
    app_main()


def main_legacy():
    """向后兼容的遗留入口"""
    cli_main()


if __name__ == "__main__":
    main()
