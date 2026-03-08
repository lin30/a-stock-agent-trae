"""
PDF 研报解析器
"""
import pdfplumber
from pathlib import Path
from typing import Optional, Dict, Any


class PDFParser:
    """PDF 解析器"""

    def __init__(self):
        pass

    def parse(self, pdf_path: str) -> Dict[str, Any]:
        """
        解析 PDF 文件

        Args:
            pdf_path: PDF 文件路径

        Returns:
            解析结果
        """
        pdf_path = Path(pdf_path)
        if not pdf_path.exists():
            raise FileNotFoundError(f"文件不存在: {pdf_path}")

        result = {
            "file_name": pdf_path.name,
            "file_path": str(pdf_path),
            "text_content": "",
            "tables": [],
            "metadata": {}
        }

        # 使用 pdfplumber 解析
        with pdfplumber.open(pdf_path) as pdf:
            # 提取元数据
            if pdf.metadata:
                result["metadata"] = {
                    "title": pdf.metadata.get("Title", ""),
                    "author": pdf.metadata.get("Author", ""),
                    "creator": pdf.metadata.get("Creator", ""),
                    "producer": pdf.metadata.get("Producer", ""),
                    "creation_date": pdf.metadata.get("CreationDate", "")
                }

            # 提取文本
            full_text = []
            for page in pdf.pages:
                text = page.extract_text()
                if text:
                    full_text.append(text)

                # 提取表格
                tables = page.extract_tables()
                if tables:
                    result["tables"].extend(tables)

            result["text_content"] = "\n".join(full_text)

        return result

    def extract_text_only(self, pdf_path: str) -> str:
        """
        仅提取文本内容（用于 LLM 分析）

        Args:
            pdf_path: PDF 文件路径

        Returns:
            文本内容
        """
        result = self.parse(pdf_path)
        return result["text_content"]

    def parse_report_info(self, pdf_path: str) -> Dict[str, str]:
        """
        尝试从研报中提取基本信息

        Args:
            pdf_path: PDF 文件路径

        Returns:
            研报基本信息
        """
        text = self.extract_text_only(pdf_path)

        info = {
            "title": "",
            "analyst": "",
            "source": "",
            "date": ""
        }

        # 简单的规则提取（后续可用 LLM 增强）
        lines = text.split("\n")

        # 标题通常在前面
        for i, line in enumerate(lines[:20]):
            if "研报" in line or "报告" in line or "投资" in line:
                if len(line) < 100:  # 标题不会太长
                    info["title"] = line.strip()
                    break

        # 查找分析师
        for line in lines:
            if "分析师" in line or "作者" in line:
                info["analyst"] = line.strip()
                break

        # 查找机构
        keywords = ["证券", "券商", "研究", "投资"]
        for line in lines[:10]:
            for kw in keywords:
                if kw in line and len(line) < 50:
                    info["source"] = line.strip()
                    break
            if info["source"]:
                break

        return info


def demo_parse():
    """演示解析功能"""
    parser = PDFParser()

    # 示例：如果有测试 PDF
    # result = parser.parse("data/reports/test.pdf")
    # print(result["text_content"][:500])

    print("PDF 解析器已就绪，请提供 PDF 文件路径")


if __name__ == "__main__":
    demo_parse()
