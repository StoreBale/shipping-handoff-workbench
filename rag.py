"""建立 SOP 向量索引：python rag.py index。"""
import argparse
from app.config import load_local_config
from app.rag import index_documents


def main():
    load_local_config()
    parser = argparse.ArgumentParser(description="將自製 SOP 以真實 Embedding 匯入 Qdrant")
    parser.add_argument("command", choices=["index"])
    parser.parse_args()
    print(f"已索引 {index_documents()} 段（固定 UUID，可重複執行）")


if __name__ == "__main__":
    main()
