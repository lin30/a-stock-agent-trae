"""
AKShare 数据接入模块
获取宏观经济、行业、个股实时数据及历史回测数据
"""
import akshare as ak
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
import time
import os
import pickle

class MarketDataFetcher:
    """市场数据获取器"""

    def __init__(self, cache_dir: str = ".cache"):
        self.cache_dir = cache_dir
        self.cache_ttl = 3600 * 24  # 缓存24小时 (历史数据变动不大)
        self._init_cache()

    def _init_cache(self):
        """初始化缓存目录"""
        if not os.path.exists(self.cache_dir):
            os.makedirs(self.cache_dir)

    def _get_cache_path(self, key: str) -> str:
        """获取缓存文件路径"""
        # 简单的文件名清理
        safe_key = "".join([c if c.isalnum() or c in "._-" else "_" for c in key])
        return os.path.join(self.cache_dir, f"{safe_key}.pkl")

    def _is_cache_valid(self, key: str) -> bool:
        """检查缓存是否有效"""
        path = self._get_cache_path(key)
        if not os.path.exists(path):
            return False
        
        # 检查文件修改时间
        mtime = os.path.getmtime(path)
        if time.time() - mtime < self.cache_ttl:
            return True
        return False

    def _get_cache(self, key: str) -> Optional[Any]:
        """获取缓存数据"""
        if self._is_cache_valid(key):
            try:
                with open(self._get_cache_path(key), 'rb') as f:
                    return pickle.load(f)
            except Exception as e:
                print(f"读取缓存失败 {key}: {e}")
        return None

    def _set_cache(self, key: str, data: Any):
        """设置缓存"""
        try:
            with open(self._get_cache_path(key), 'wb') as f:
                pickle.dump(data, f)
        except Exception as e:
            print(f"写入缓存失败 {key}: {e}")

    # ========== 宏观经济数据 ==========

    def get_macro_indicators(self) -> Dict[str, float]:
        """获取宏观经济指标"""
        cache_key = "macro_indicators"
        cached = self._get_cache(cache_key)
        if cached:
            return cached

        indicators = {}
        try:
            # GDP
            try:
                gdp_data = ak.macro_china_gdp()
                if not gdp_data.empty:
                    latest_gdp = gdp_data.iloc[-1]
                    indicators['gdp_growth'] = float(latest_gdp.iloc[3]) if len(latest_gdp) > 3 else None
            except: pass

            # CPI
            try:
                cpi_data = ak.macro_china_cpi_yearly()
                if not cpi_data.empty:
                    latest_cpi = cpi_data.iloc[-1]
                    indicators['cpi'] = float(latest_cpi['全国'] if '全国' in latest_cpi else latest_cpi.iloc[1])
            except: pass

            # PPI
            try:
                ppi_data = ak.macro_china_ppi_yearly()
                if not ppi_data.empty:
                    latest_ppi = ppi_data.iloc[-1]
                    indicators['ppi'] = float(latest_ppi.iloc[1]) if len(latest_ppi) > 1 else None
            except: pass

            # PMI
            try:
                pmi_data = ak.macro_china_pmim()
                if not pmi_data.empty:
                    latest_pmi = pmi_data.iloc[-1]
                    if '制造业PMI' in latest_pmi:
                        indicators['pmi_manufacturing'] = float(latest_pmi['制造业PMI'])
            except: pass

            # M2
            try:
                m2_data = ak.macro_china_m2()
                if not m2_data.empty:
                    latest_m2 = m2_data.iloc[-1]
                    if len(latest_m2) > 1:
                        indicators['m2_growth'] = float(latest_m2.iloc[1]) if len(latest_m2) > 1 else 8.0
            except: pass

            # LPR
            try:
                lpr_data = ak.macro_china_lpr()
                if not lpr_data.empty:
                    latest_lpr = lpr_data.iloc[-1]
                    if '1年期' in latest_lpr:
                        indicators['interest_rate'] = float(latest_lpr['1年期'])
            except: pass

            # 汇率
            try:
                fx_data = ak.fx_spot_usdcny()
                if not fx_data.empty:
                    indicators['usdcny'] = float(fx_data.iloc[0]['现汇买入'])
            except: pass

        except Exception as e:
            print(f"获取宏观经济数据失败: {e}")

        self._set_cache(cache_key, indicators)
        return indicators

    # ========== 行业数据 ==========

    def get_industry_list(self) -> List[str]:
        """获取行业列表"""
        cache_key = "industry_list"
        cached = self._get_cache(cache_key)
        if cached:
            return cached

        industries = []
        try:
            sw_data = ak.sw_index_cons(symbol="SW801010")
            if not sw_data.empty:
                industries = sw_data['行业名称'].unique().tolist()
        except Exception as e:
            print(f"获取行业列表失败: {e}")
            industries = ["银行", "非银金融", "房地产", "医药生物", "电子", "计算机", "新能源"]

        self._set_cache(cache_key, industries)
        return industries

    def get_industry_stocks(self, industry_name: str) -> List[Dict[str, str]]:
        """获取行业成分股"""
        cache_key = f"industry_stocks_{industry_name}"
        cached = self._get_cache(cache_key)
        if cached:
            return cached

        stocks = []
        try:
            sw_data = ak.sw_index_cons(indicator_name="SW2021")
            if not sw_data.empty:
                industry_data = sw_data[sw_data['行业名称'].str.contains(industry_name, na=False)]
                if not industry_data.empty:
                    for _, row in industry_data.iterrows():
                        stocks.append({
                            "code": str(row['股票代码']),
                            "name": row['股票名称']
                        })
        except Exception as e:
            print(f"获取行业成分股失败: {e}")

        self._set_cache(cache_key, stocks)
        return stocks

    # ========== 个股数据 (实时 & 历史) ==========

    def get_stock_info(self, symbol: str) -> Dict[str, Any]:
        """获取个股实时信息"""
        cache_key = f"stock_info_{symbol}"
        # 实时数据缓存时间短一点
        old_ttl = self.cache_ttl
        self.cache_ttl = 60 # 1分钟
        cached = self._get_cache(cache_key)
        self.cache_ttl = old_ttl
        
        if cached:
            return cached

        info = {}
        try:
            if '.' not in symbol:
                symbol_query = symbol
            else:
                symbol_query = symbol.split('.')[0]

            quote_data = ak.stock_zh_a_spot_em()
            stock_data = quote_data[quote_data['代码'] == symbol_query]

            if not stock_data.empty:
                row = stock_data.iloc[0]
                info = {
                    'code': row['代码'],
                    'name': row['名称'],
                    'price': float(row['最新价']),
                    'change_pct': float(row['涨跌幅']),
                    'volume': float(row['成交量']),
                    'amount': float(row['成交额']),
                    'pe': float(row['市盈率-动态']) if '市盈率-动态' in row and row['市盈率-动态'] != '-' else None,
                    'pb': float(row['市净率']) if '市净率' in row and row['市净率'] != '-' else None,
                    'market_cap': float(row['总市值']) if '总市值' in row else None,
                    'turnover_rate': float(row['换手率']) if '换手率' in row and row['换手率'] != '-' else 0.0,
                    'volume_ratio': float(row['量比']) if '量比' in row and row['量比'] != '-' else 0.0,
                }
        except Exception as e:
            print(f"获取个股信息失败 {symbol}: {e}")

        self._set_cache(cache_key, info)
        return info

    def get_stock_history(self, symbol: str, period: str = "daily", start_date: str = None, end_date: str = None) -> pd.DataFrame:
        """获取个股历史行情 (基础OHLCV)"""
        cache_key = f"stock_history_{symbol}_{period}_{start_date}_{end_date}"
        cached = self._get_cache(cache_key)
        if cached is not None:
            return cached

        df = pd.DataFrame()
        try:
            if end_date is None:
                end_date = datetime.now().strftime("%Y%m%d")
            if start_date is None:
                start_date = (datetime.now() - timedelta(days=365)).strftime("%Y%m%d")

            # 只有日线支持指定日期区间，akshare API 特性
            if period == "daily":
                df = ak.stock_zh_a_hist(symbol=symbol, period=period, start_date=start_date, end_date=end_date, adjust="qfq")
            else:
                # 周/月线可能不支持 start/end，先获取全部再过滤
                df = ak.stock_zh_a_hist(symbol=symbol, period=period, adjust="qfq")
                # TODO: 过滤日期
                
        except Exception as e:
            print(f"获取历史行情失败 {symbol}: {e}")

        self._set_cache(cache_key, df)
        return df

    def get_stock_valuation_history(self, symbol: str, period: str = "全部") -> pd.DataFrame:
        """
        获取个股历史估值 (PE/PB等)
        注意：akshare的stock_zh_valuation_baidu返回较慢，且只有最近几年
        """
        cache_key = f"stock_valuation_{symbol}_{period}"
        cached = self._get_cache(cache_key)
        if cached is not None:
            return cached

        df = pd.DataFrame()
        try:
            # 百度接口获取PE-TTM
            df_pe = ak.stock_zh_valuation_baidu(symbol=symbol, indicator="市盈率(TTM)", period=period)
            if not df_pe.empty:
                df_pe = df_pe.rename(columns={"date": "日期", "value": "pe_ttm"})
                df_pe["日期"] = pd.to_datetime(df_pe["日期"])
            
            # 百度接口获取PB
            df_pb = ak.stock_zh_valuation_baidu(symbol=symbol, indicator="市净率", period=period)
            if not df_pb.empty:
                df_pb = df_pb.rename(columns={"date": "日期", "value": "pb"})
                df_pb["日期"] = pd.to_datetime(df_pb["日期"])
            
            # 合并
            if not df_pe.empty and not df_pb.empty:
                df = pd.merge(df_pe, df_pb, on="日期", how="outer")
            elif not df_pe.empty:
                df = df_pe
            elif not df_pb.empty:
                df = df_pb
                
        except Exception as e:
            print(f"获取历史估值失败 {symbol}: {e}")

        self._set_cache(cache_key, df)
        return df

    def get_history_with_indicators(self, symbol: str, start_date: str = "20200101", end_date: str = None) -> pd.DataFrame:
        """
        获取包含技术指标和估值指标的完整历史数据 (用于回测)
        """
        # 1. 获取基础行情 (前复权)
        df_price = self.get_stock_history(symbol, period="daily", start_date=start_date, end_date=end_date)
        if df_price.empty:
            return pd.DataFrame()
        
        # 统一日期格式
        df_price["日期"] = pd.to_datetime(df_price["日期"])
        df_price = df_price.set_index("日期").sort_index()

        # 2. 获取估值数据
        df_val = self.get_stock_valuation_history(symbol, period="全部")
        if not df_val.empty:
            df_val = df_val.set_index("日期").sort_index()
            # 合并，并向前填充估值数据 (因为估值可能非交易日也有，或者缺失)
            df_price = df_price.join(df_val, how="left")
            df_price["pe_ttm"] = df_price["pe_ttm"].ffill()
            df_price["pb"] = df_price["pb"].ffill()

        # 3. 计算技术指标 (纯Pandas实现)
        close = df_price["收盘"]
        
        # MA (移动平均)
        df_price["MA5"] = close.rolling(window=5).mean()
        df_price["MA20"] = close.rolling(window=20).mean()
        df_price["MA60"] = close.rolling(window=60).mean()
        
        # RSI (相对强弱指数) - 14日
        delta = close.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        rs = gain / loss
        df_price["RSI14"] = 100 - (100 / (1 + rs))

        # MACD (12, 26, 9)
        exp12 = close.ewm(span=12, adjust=False).mean()
        exp26 = close.ewm(span=26, adjust=False).mean()
        df_price["MACD_DIF"] = exp12 - exp26
        df_price["MACD_DEA"] = df_price["MACD_DIF"].ewm(span=9, adjust=False).mean()
        df_price["MACD_Hist"] = 2 * (df_price["MACD_DIF"] - df_price["MACD_DEA"])

        # 历史分位数计算 (滚动3年PE分位)
        if "pe_ttm" in df_price.columns:
            df_price["pe_percentile"] = df_price["pe_ttm"].rolling(window=250*3, min_periods=250).apply(
                lambda x: pd.Series(x).rank(pct=True).iloc[-1] * 100
            )

        return df_price.dropna(subset=["收盘"]) # 移除没有价格的行

    def calculate_peg(self, pe: float, profit_growth: float) -> float:
        """计算 PEG = PE / (净利润增速 * 100)"""
        if pe is None or profit_growth is None:
            return 999.0
        if pe < 0: # 亏损
            return 999.0
        if profit_growth <= 0: # 负增长
            return 999.0
        
        return round(pe / profit_growth, 2)

    def calculate_roe(self, pe: float, pb: float) -> float:
        """计算 ROE = PB / PE * 100"""
        if pe and pe > 0 and pb and pb > 0:
            return round((pb / pe) * 100, 2)
        return 0.0

    def get_stock_financials(self, symbol: str) -> Dict[str, float]:
        """
        获取个股核心财务指标 (营收增速, 净利润增速, 营收绝对值)
        使用 ak.stock_financial_abstract 接口
        """
        cache_key = f"stock_financials_{symbol}"
        cached = self._get_cache(cache_key)
        if cached:
            return cached

        metrics = {"revenue_growth": 0.0, "profit_growth": 0.0, "revenue_ttm": 0.0}
        try:
            # 获取财务摘要
            df = ak.stock_financial_abstract(symbol=symbol)
            if not df.empty:
                # 找到 "营业总收入" 行
                rev_row = df[df["指标"] == "营业总收入"]
                prof_row = df[df["指标"] == "归母净利润"]
                
                if not rev_row.empty and not prof_row.empty:
                    # 获取列名（排除前两列 '选项', '指标'）
                    date_cols = [c for c in df.columns if c not in ['选项', '指标']]
                    if len(date_cols) >= 5:
                        current_col = date_cols[0]
                        last_year_col = date_cols[4] # 去年同期
                        
                        try:
                            # 计算营收增速
                            rev_curr = float(rev_row[current_col].iloc[0])
                            rev_last = float(rev_row[last_year_col].iloc[0])
                            
                            # 保存营收绝对值 (简单估算，单位：元，akshare通常返回万或亿，需确认)
                            # 观察 akshare 返回，通常是原始数值字符串
                            metrics["revenue_ttm"] = rev_curr
                            
                            if rev_last != 0:
                                metrics["revenue_growth"] = (rev_curr - rev_last) / abs(rev_last) * 100
                                
                            # 计算净利润增速
                            prof_curr = float(prof_row[current_col].iloc[0])
                            prof_last = float(prof_row[last_year_col].iloc[0])
                            if prof_last != 0:
                                metrics["profit_growth"] = (prof_curr - prof_last) / abs(prof_last) * 100
                        except:
                            pass
                            
        except Exception as e:
            # print(f"获取财务指标失败 {symbol}: {e}")
            pass
            
        self._set_cache(cache_key, metrics)
        return metrics

    def search_stock_code(self, keyword: str) -> Optional[str]:
        """
        根据名称搜索股票代码 (模糊匹配)
        返回最匹配的一个代码
        """
        # 尝试从缓存获取全市场股票列表
        cache_key = "all_stocks_list"
        
        # 临时调整TTL以获取长效缓存
        old_ttl = self.cache_ttl
        self.cache_ttl = 3600 * 24 * 7 # 7天
        cached_stocks = self._get_cache(cache_key)
        self.cache_ttl = old_ttl
        
        if not cached_stocks:
            try:
                # 获取全市场实时行情（包含代码和名称）
                df = ak.stock_zh_a_spot_em()
                if not df.empty:
                    cached_stocks = df[['代码', '名称']].to_dict('records')
                    self._set_cache(cache_key, cached_stocks)
            except Exception as e:
                print(f"获取全市场股票列表失败: {e}")
                return None
        
        if not cached_stocks:
            return None
            
        # 搜索逻辑
        # 1. 精确匹配
        for stock in cached_stocks:
            if stock['名称'] == keyword:
                return stock['代码']
                
        # 2. 包含匹配 (优先返回字数最少的，通常是正主)
        matches = []
        for stock in cached_stocks:
            if keyword in stock['名称']:
                matches.append(stock)
        
        if matches:
            # 按名称长度排序，例如搜"茅台"，"贵州茅台"比"茅台xxx"更短
            matches.sort(key=lambda x: len(x['名称']))
            return matches[0]['代码']
                
        return None

    def get_sector_fundamentals_proxy(self, sector_stocks: List[Dict[str, str]]) -> Dict[str, float]:
        """
        获取板块基本面代理指标 (基于列表前5只股票)
        """
        # 假设输入的 sector_stocks 已经包含一些信息，或者我们只取前5个做采样
        top_stocks = sector_stocks[:5] 
        
        total_rev_growth = 0
        total_pe = 0
        count = 0
        
        for stock in top_stocks:
            code = stock["code"]
            # 获取实时PE
            info = self.get_stock_info(code)
            pe = info.get("pe")
            
            # 获取增速
            fin = self.get_stock_financials(code)
            growth = fin.get("revenue_growth", 0)
            
            if pe is not None and pe > 0: # 过滤亏损股
                total_pe += pe
                total_rev_growth += growth
                count += 1
                
        if count > 0:
            return {
                "avg_pe": total_pe / count,
                "avg_revenue_growth": total_rev_growth / count
            }
        return {"avg_pe": 0, "avg_revenue_growth": 0}

    def get_market_overview(self) -> Dict[str, Any]:
        """获取市场概览"""
        # (简化版，复用现有逻辑，不做大改)
        return {
            'market_sentiment': '中性',
            'sh_index': 3000.0,
            'sh_change': 0.0
        }

if __name__ == "__main__":
    fetcher = MarketDataFetcher()
    print("正在获取平安银行(000001)历史数据与指标...")
    df = fetcher.get_history_with_indicators("000001", start_date="20230101")
    if not df.empty:
        print("\n数据预览:")
        print(df[["收盘", "MA20", "pe_ttm", "RSI14"]].tail())
        print(f"\n总行数: {len(df)}")
    else:
        print("未获取到数据")
