"""
PDF研报处理模块
解析PDF文件，提取关键内容
"""
import pdfplumber
from typing import Dict, List, Optional
import os
import re
from datetime import datetime


class PDFProcessor:
    """PDF研报处理类"""

    def __init__(self):
        self.supported_extensions = ['.pdf']

    def is_pdf_file(self, file_path: str) -> bool:
        """检查是否为PDF文件"""
        return file_path.lower().endswith('.pdf')

    def extract_text(self, file_path: str) -> str:
        """
        从PDF文件中提取文本内容

        Args:
            file_path: PDF文件路径

        Returns:
            提取的文本内容
        """
        if not self.is_pdf_file(file_path):
            raise ValueError("文件不是PDF格式")

        if not os.path.exists(file_path):
            raise FileNotFoundError(f"文件不存在: {file_path}")

        text_content = []

        try:
            with pdfplumber.open(file_path) as pdf:
                for page in pdf.pages:
                    text = page.extract_text()
                    if text:
                        text_content.append(text)

            return "\n".join(text_content)

        except Exception as e:
            raise Exception(f"PDF解析失败: {str(e)}")

    def extract_metadata(self, file_path: str) -> Dict[str, str]:
        """
        提取PDF文件元数据

        Args:
            file_path: PDF文件路径

        Returns:
            元数据字典
        """
        metadata = {
            'filename': os.path.basename(file_path),
            'file_size': os.path.getsize(file_path),
            'last_modified': datetime.fromtimestamp(os.path.getmtime(file_path)).strftime('%Y-%m-%d %H:%M:%S'),
            'page_count': 0,
            'title': '',
            'author': '',
            'subject': ''
        }

        try:
            with pdfplumber.open(file_path) as pdf:
                metadata['page_count'] = len(pdf.pages)

                # 尝试提取一些常见的元数据
                if hasattr(pdf, 'metadata'):
                    pdf_metadata = pdf.metadata or {}
                    metadata['title'] = pdf_metadata.get('title', '')
                    metadata['author'] = pdf_metadata.get('author', '')
                    metadata['subject'] = pdf_metadata.get('subject', '')

        except Exception as e:
            print(f"提取元数据失败: {str(e)}")

        return metadata

    def extract_key_sections(self, text: str) -> Dict[str, str]:
        """
        从文本中提取关键部分

        Args:
            text: PDF文本内容

        Returns:
            关键部分字典
        """
        sections = {
            'title': '',
            'summary': '',
            'analysis': '',
            'conclusion': '',
            'recommendations': '',
            'key_points': []
        }

        # 简单的文本分析逻辑
        lines = text.split('\n')
        current_section = 'unknown'

        for line in lines:
            line = line.strip()
            if not line:
                continue

            # 根据常见标题识别部分
            if re.match(r'^(投资要点|核心观点|摘要|Summary|Abstract)', line, re.IGNORECASE):
                current_section = 'summary'
            elif re.match(r'^(行业分析|市场分析|Analysis|Analysis)', line, re.IGNORECASE):
                current_section = 'analysis'
            elif re.match(r'^(结论|Conclusion|结论与建议)', line, re.IGNORECASE):
                current_section = 'conclusion'
            elif re.match(r'^(投资建议|Recommendation|建议)', line, re.IGNORECASE):
                current_section = 'recommendations'
            elif re.match(r'^(一、|1\.|1、|核心要点|Key Points)', line, re.IGNORECASE):
                current_section = 'key_points'

            # 收集内容
            if current_section == 'key_points':
                sections['key_points'].append(line)
            elif current_section != 'unknown':
                if current_section not in sections:
                    sections[current_section] = line
                else:
                    sections[current_section] += '\n' + line

        return sections

    def process_report(self, file_path: str) -> Dict[str, any]:
        """
        处理整个PDF研报

        Args:
            file_path: PDF文件路径

        Returns:
            处理结果字典
        """
        result = {
            'metadata': {},
            'content': {},
            'extracted_text': '',
            'error': None
        }

        try:
            # 提取元数据
            result['metadata'] = self.extract_metadata(file_path)

            # 提取文本
            text = self.extract_text(file_path)
            result['extracted_text'] = text

            # 提取关键部分
            result['content'] = self.extract_key_sections(text)

        except Exception as e:
            result['error'] = str(e)
            print(f"处理PDF失败: {str(e)}")

        return result


def demo_processor():
    """演示PDF处理器"""
    processor = PDFProcessor()

    # 示例文件路径（请替换为实际的PDF文件路径）
    example_pdf = "data/reports/example_report.pdf"

    if os.path.exists(example_pdf):
        print(f"处理PDF文件: {example_pdf}")
        result = processor.process_report(example_pdf)

        print("\n=== 元数据 ===")
        for key, value in result['metadata'].items():
            print(f"{key}: {value}")

        print("\n=== 关键部分 ===")
        for key, value in result['content'].items():
            if isinstance(value, list):
                print(f"{key}:")
                for item in value[:3]:  # 只显示前3个要点
                    print(f"  - {item}")
            else:
                print(f"{key}: {value[:200]}...")  # 显示前200个字符

    else:
        print(f"示例文件不存在: {example_pdf}")
        print("请创建一个PDF文件进行测试")


if __name__ == "__main__":
    demo_processor()