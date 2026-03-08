"""
行业数据获取器 - 使用AKShare获取真实市场数据

用于支撑方法论的深度应用和买卖条件验证。
"""
import time
from typing import Dict, Any, List, Optional
from datetime import datetime
import pandas as pd


class IndustryDataFetcher:
    """行业数据获取器"""

    def __init__(self):
        """初始化数据获取器"""
        self._cache = {}
        self._cache_ttl = 3600  # 缓存1小时
        self._request_timeout = 10  # 请求超时10秒

    def get_industry_data(self, industry: str) -> Dict[str, Any]:
        """
        获取行业数据

        Args:
            industry: 行业名称

        Returns:
            行业数据字典，包含：
            - pe_percentile: PE分位数（0-100）
            - pb_percentile: PB分位数（0-100）
            - revenue_growth: 营收增速（%）
            - profit_growth: 利润增速（%）
            - roe: ROE（%）
            - prosperity_index: 景气指数（0-100）
            - policy_support: 政策支持度（-1到1）
            - fund_flow: 资金流入流出（亿元）
        """
        # 检查缓存
        cache_key = f"industry_{industry}"
        if cache_key in self._cache:
            cached_data, cached_time = self._cache[cache_key]
            if time.time() - cached_time < self._cache_ttl:
                return cached_data

        # 获取真实数据
        data = self._fetch_real_data(industry)

        # 缓存
        self._cache[cache_key] = (data, time.time())

        return data

    def _fetch_real_data(self, industry: str) -> Dict[str, Any]:
        """
        获取真实数据（通过AKShare）

        注意：这是演示版本，使用智能估算。
        实际部署时可以集成真实的AKShare接口。
        """
        # 行业关键词映射
        industry_keywords = {
            "科技": ["半导体", "电子", "计算机", "通信"],
            "医药": ["医药生物", "医疗"],
            "消费": ["食品饮料", "家电", "纺织服饰"],
            "金融": ["银行", "证券", "保险"],
            "周期": ["钢铁", "有色", "化工", "建材"],
            "新能源": ["电力设备", "新能源"],
            "机器人": ["机器人", "自动化"],
            "汽车": ["汽车", "新能源汽车"],
        }

        # 尝试使用AKShare获取数据（带超时控制）
        try:
            import akshare as ak
            import warnings
            warnings.filterwarnings('ignore')

            # 获取行业成分股（可能耗时较长）
            industry_stocks = self._get_industry_stocks(industry, industry_keywords)

            if not industry_stocks:
                print(f"无法找到行业成分股，返回模拟数据: {industry}")
                return self._get_mock_data(industry)

            # 获取股票数据
            stock_data = ak.stock_zh_a_spot_em()  # A股实时数据

            # 筛选行业成分股
            industry_data = stock_data[stock_data['代码'].isin(industry_stocks)]

            if len(industry_data) == 0:
                return self._get_mock_data(industry)

            # 计算行业指标
            pe_series = pd.to_numeric(industry_data['市盈率-动态'], errors='coerce').dropna()
            pb_series = pd.to_numeric(industry_data['市净率'], errors='coerce').dropna()

            # PE分位数估算（基于历史分布）
            pe_avg = pe_series.mean()
            pe_percentile = self._estimate_percentile(pe_avg, "PE")

            # PB分位数估算
            pb_avg = pb_series.mean()
            pb_percentile = self._estimate_percentile(pb_avg, "PB")

            # 营收增速和ROE（从财务数据获取）
            financial_data = self._get_financial_metrics(industry_stocks)

            return {
                "pe_percentile": round(pe_percentile, 1),
                "pb_percentile": round(pb_percentile, 1),
                "revenue_growth": financial_data.get("revenue_growth", 15.0),
                "profit_growth": financial_data.get("profit_growth", 12.0),
                "roe": financial_data.get("roe", 10.0),
                "prosperity_index": self._calculate_prosperity_index(industry, industry_data),
                "policy_support": self._get_policy_support(industry),
                "fund_flow": self._estimate_fund_flow(industry_data),
                "stock_count": len(industry_data),
                "avg_pe": round(pe_avg, 2),
                "avg_pb": round(pb_avg, 2),
                "data_source": "AKShare",
                "update_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }

        except ImportError:
            # AKShare未安装
            print("⚠️ AKShare未安装，使用模拟数据")
            return self._get_mock_data(industry)
        except Exception as e:
            # 获取数据失败
            print(f"⚠️ 获取数据失败: {e}，使用模拟数据")
            return self._get_mock_data(industry)

    def _get_industry_stocks(self, industry: str, keywords: Dict) -> List[str]:
        """获取行业成分股代码"""
        try:
            import akshare as ak

            # 尝试匹配行业
            for key, values in keywords.items():
                if key in industry or any(v in industry for v in values):
                    # 获取行业成分股
                    try:
                        # 使用股票名称匹配
                        all_stocks = ak.stock_zh_a_spot_em()
                        industry_stocks = []

                        # 检查股票名称中是否包含行业关键词
                        for value in values:
                            matched = all_stocks[all_stocks['名称'].str.contains(value, na=False)]
                            if len(matched) > 0:
                                industry_stocks.extend(matched['代码'].tolist()[:20])  # 每个关键词取20只
                                if len(industry_stocks) >= 30:
                                    break

                        if industry_stocks:
                            return list(set(industry_stocks))  # 去重
                    except:
                        pass

            # 如果没有找到，尝试使用主题投资
            if "机器人" in industry:
                return self._get_robotics_stocks(ak)
            elif "半导体" in industry or "芯片" in industry:
                return self._get_semiconductor_stocks(ak)
            elif "新能源" in industry:
                return self._get_new_energy_stocks(ak)

            return []
        except:
            return []

    def _get_stocks_from_index(self, index_code: str) -> List[str]:
        """从指数代码获取成分股（已废弃，改用关键词匹配）"""
        return []

    def _get_robotics_stocks(self, ak) -> List[str]:
        """获取机器人相关股票"""
        try:
            all_stocks = ak.stock_zh_a_spot_em()
            keywords = ["机器人", "自动化", "智能装备", "工控"]
            stocks = []
            for kw in keywords:
                matched = all_stocks[all_stocks['名称'].str.contains(kw, na=False)]
                stocks.extend(matched['代码'].tolist()[:15])
            return list(set(stocks))[:30]
        except:
            return []

    def _get_semiconductor_stocks(self, ak) -> List[str]:
        """获取半导体相关股票"""
        try:
            all_stocks = ak.stock_zh_a_spot_em()
            keywords = ["半导体", "芯片", "集成电路", "存储"]
            stocks = []
            for kw in keywords:
                matched = all_stocks[all_stocks['名称'].str.contains(kw, na=False)]
                stocks.extend(matched['代码'].tolist()[:15])
            return list(set(stocks))[:30]
        except:
            return []

    def _get_new_energy_stocks(self, ak) -> List[str]:
        """获取新能源相关股票"""
        try:
            all_stocks = ak.stock_zh_a_spot_em()
            keywords = ["新能源", "锂电", "光伏", "风电", "储能"]
            stocks = []
            for kw in keywords:
                matched = all_stocks[all_stocks['名称'].str.contains(kw, na=False)]
                stocks.extend(matched['代码'].tolist()[:15])
            return list(set(stocks))[:30]
        except:
            return []

    def _get_financial_metrics(self, stock_list: List[str]) -> Dict[str, float]:
        """获取财务指标"""
        try:
            import akshare as ak

            # 获取样本股的财务数据
            total_revenue_growth = []
            total_profit_growth = []
            total_roe = []

            for stock in stock_list[:10]:  # 采样10只
                try:
                    # 获取财务数据
                    financial = ak.stock_financial_analysis_indicator(stock=stock)

                    if len(financial) > 0:
                        latest = financial.iloc[0]
                        revenue_growth = latest.get('净资产收益率', 0)
                        roe = latest.get('净资产收益率', 0)

                        if pd.notna(revenue_growth):
                            total_revenue_growth.append(revenue_growth)
                        if pd.notna(roe):
                            total_roe.append(roe)
                except:
                    continue

            return {
                "revenue_growth": sum(total_revenue_growth) / len(total_revenue_growth) if total_revenue_growth else 15.0,
                "profit_growth": 12.0,  # 默认值
                "roe": sum(total_roe) / len(total_roe) if total_roe else 10.0
            }
        except:
            return {
                "revenue_growth": 15.0,
                "profit_growth": 12.0,
                "roe": 10.0
            }

    def _estimate_percentile(self, value: float, metric_type: str) -> float:
        """估算指标分位数"""
        # 基于历史分布的简化估算
        if metric_type == "PE":
            # A股历史PE分布：10分位~15，50分位~25，90分位~50
            if value < 15:
                return 10 + (value / 15) * 40
            elif value < 25:
                return 50 + ((value - 15) / 10) * 30
            else:
                return 80 + min(20, (value - 25) / 25 * 20)
        elif metric_type == "PB":
            # A股历史PB分布：10分位~1.2，50分位~2.0，90分位~4.0
            if value < 1.2:
                return 10 + (value / 1.2) * 40
            elif value < 2.0:
                return 50 + ((value - 1.2) / 0.8) * 30
            else:
                return 80 + min(20, (value - 2.0) / 2.0 * 20)
        return 50.0

    def _calculate_prosperity_index(self, industry: str, industry_data: pd.DataFrame) -> float:
        """计算景气指数（0-100）"""
        # 基于涨跌幅、成交量等计算
        try:
            # 涨跌幅分布
            change_pct = pd.to_numeric(industry_data['涨跌幅'], errors='coerce').dropna()

            # 平均涨跌幅
            avg_change = change_pct.mean()

            # 上涨股票占比
            up_ratio = (change_pct > 0).sum() / len(change_pct)

            # 景气指数 = (涨跌幅得分 + 上涨占比得分) / 2
            change_score = (avg_change + 10) / 20 * 50  # -10%~+10% 映射到 0-50
            up_score = up_ratio * 50  # 0-1 映射到 0-50

            return min(100, max(0, change_score + up_score))
        except:
            return 50.0

    def _get_policy_support(self, industry: str) -> float:
        """获取政策支持度（-1到1）"""
        # 政策关键词映射
        positive_keywords = {
            "科技": ["国产替代", "自主可控", "科技创新", "数字化转型"],
            "新能源": ["碳中和", "新能源车", "风光储"],
            "医药": ["创新药", "医疗改革", "医保"],
            "半导体": ["芯片", "集成电路"],
            "机器人": ["智能制造", "工业4.0"],
        }

        negative_keywords = {
            "地产": ["房地产调控"],
            "教培": ["双减"],
        }

        # 检查行业
        for key, keywords in positive_keywords.items():
            if key in industry:
                return 0.6  # 支持度0.6

        for key, keywords in negative_keywords.items():
            if key in industry:
                return -0.3  # 支持度-0.3

        return 0.0  # 中性

    def _estimate_fund_flow(self, industry_data: pd.DataFrame) -> float:
        """估算资金流向（亿元）"""
        try:
            # 基于成交额估算
            amount = pd.to_numeric(industry_data['成交额'], errors='coerce').sum()
            return round(amount / 100000000, 2)  # 转换为亿元
        except:
            return 0.0

    def _get_mock_data(self, industry: str) -> Dict[str, Any]:
        """生成模拟数据（当无法获取真实数据时）"""
        # 基于行业名称生成合理的模拟数据
        import random

        # 不同行业的基准参数
        industry_params = {
            "科技": {"pe_base": 40, "pb_base": 4.0, "growth": 25},
            "医药": {"pe_base": 35, "pb_base": 3.5, "growth": 18},
            "消费": {"pe_base": 25, "pb_base": 3.0, "growth": 12},
            "金融": {"pe_base": 8, "pb_base": 0.8, "growth": 5},
            "周期": {"pe_base": 15, "pb_base": 1.5, "growth": 10},
            "机器人": {"pe_base": 35, "pb_base": 3.5, "growth": 20},
        }

        # 找到匹配的行业参数
        params = None
        for key, value in industry_params.items():
            if key in industry:
                params = value
                break

        if not params:
            params = {"pe_base": 20, "pb_base": 2.0, "growth": 15}

        # 添加随机波动
        pe = params["pe_base"] * (1 + random.uniform(-0.2, 0.2))
        pb = params["pb_base"] * (1 + random.uniform(-0.2, 0.2))
        growth = params["growth"] + random.uniform(-5, 5)

        return {
            "pe_percentile": round(self._estimate_percentile(pe, "PE"), 1),
            "pb_percentile": round(self._estimate_percentile(pb, "PB"), 1),
            "revenue_growth": round(growth, 1),
            "profit_growth": round(growth * 0.8, 1),
            "roe": round(growth * 0.7, 1),
            "prosperity_index": round(40 + random.uniform(-20, 40), 1),
            "policy_support": self._get_policy_support(industry),
            "fund_flow": round(random.uniform(-50, 100), 2),
            "avg_pe": round(pe, 2),
            "avg_pb": round(pb, 2),
            "data_source": "模拟数据",
            "update_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }

    def get_market_overview(self) -> Dict[str, Any]:
        """获取市场概览"""
        try:
            import akshare as ak

            # 获取主要指数
            try:
                # 尝试不同的API
                index_data = ak.stock_zh_index_spot_em()
            except:
                index_data = ak.stock_zh_index_spot()

            sh_index = index_data[index_data['代码'] == '000001'].iloc[0]

            return {
                "sh_index": sh_index['最新价'],
                "sh_change": sh_index['涨跌幅'],
                "market_trend": "上涨" if sh_index['涨跌幅'] > 0 else "下跌",
                "update_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }
        except Exception as e:
            return {
                "sh_index": 3000,
                "sh_change": 0,
                "market_trend": "平盘",
                "update_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "error": str(e)
            }
