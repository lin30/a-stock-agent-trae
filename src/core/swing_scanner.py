"""
波段交易扫描服务 (Swing Trading Scanner Service)
核心理念：看长做短 —— 战略看基本面，战术做波段
"""
from typing import List, Dict, Any
from src.utils.market_data import MarketDataFetcher
import time
import threading
import json
import os

class SwingScanner:
    """波段交易扫描器 (基于方法论)"""
    
    def __init__(self):
        self.fetcher = MarketDataFetcher()
        # 缓存
        self.cache = None
        self.cache_time = 0
        self.cache_duration = 3600 # 1小时缓存
        self.cache_file = "data/scanner_cache.json"
        
        # 扫描状态
        self.is_scanning = False
        
        # 市场快照
        self.market_snapshot = {}
        self._refresh_market_snapshot()
        
        # 加载方法论数据
        self.methodology_file = "data/methodologies/tech_sectors_extended.json"
        self.sectors_data = self._load_methodology_sectors()
        
        # 解析目标赛道 (异步执行，避免阻塞启动)
        self.target_sectors = []
        self.is_initializing = True
        threading.Thread(target=self._async_init_sectors).start()
        
        # 尝试加载本地缓存
        self._load_cache_from_disk()

    def _refresh_market_snapshot(self):
        """拉取全市场实时行情快照"""
        try:
            # print("正在拉取全市场行情快照...")
            # 注意：如果网络慢这里会阻塞，最好也异步，但为了数据一致性暂且同步
            # 或者只在 analyze_sector 里按需取
            # 为了避免启动慢，我们这里先不拉，改为在 scan_all 触发时拉一次
            pass
        except Exception as e:
            print(f"快照拉取失败: {e}")

    def trigger_scan(self):
        """触发后台扫描"""
        if self.is_scanning or self.is_initializing: 
            return
            
        def run_scan():
            self.is_scanning = True
            try:
                # 刷新快照
                print("正在刷新全市场行情快照...")
                import akshare as ak
                try:
                    df = ak.stock_zh_a_spot_em()
                    for _, row in df.iterrows():
                        self.market_snapshot[row['代码']] = {
                            'price': row['最新价'],
                            'pe': row['市盈率-动态'],
                            'pb': row['市净率'],
                            'total_mv': row['总市值']
                        }
                except Exception as e:
                    print(f"快照拉取失败: {e}")

                results = []
                # 使用解析出的赛道进行扫描
                for sector in self.target_sectors:
                    try:
                        sector_result = self.analyze_sector(sector)
                        results.append(sector_result)
                    except Exception as e:
                        print(f"扫描板块 {sector['name']} 出错: {e}")
                        results.append({
                            "name": sector['name'],
                            "error": str(e),
                            "stocks": []
                        })
                
                # 更新缓存
                self.cache = results
                self.cache_time = time.time()
                self._save_cache_to_disk() # 保存到磁盘
            finally:
                self.is_scanning = False
                
        thread = threading.Thread(target=run_scan)
        thread.start()

    def _async_init_sectors(self):
        """后台初始化赛道解析"""
        try:
            self.target_sectors = self._parse_sectors()
        except Exception as e:
            print(f"赛道解析失败: {e}")
        finally:
            self.is_initializing = False
            print("赛道解析完成，系统就绪。")

    def _load_methodology_sectors(self):
        """加载方法论JSON"""
        if os.path.exists(self.methodology_file):
            try:
                with open(self.methodology_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                print(f"加载方法论失败: {e}")
        return {}

    def _parse_sectors(self):
        """解析赛道和龙头股"""
        sectors = []
        data = self.sectors_data.get('sectors', {})
        
        print("正在解析方法论赛道...")
        
        for category in ['future_industries', 'existing_tracks']:
            if category in data:
                for s in data[category].get('sectors', []):
                    # 提取A股龙头
                    codes = []
                    leading = s.get('leading_stocks', {})
                    names = []
                    
                    if 'a_shares' in leading:
                        names.extend(leading['a_shares'])
                    elif 'china' in leading:
                        names.extend(leading['china'])
                    
                    # 限制每个赛道只扫前3个龙头，避免太慢
                    for name in names[:3]:
                        code = self.fetcher.search_stock_code(name)
                        if code:
                            codes.append(code)
                        else:
                            # 简单的备用映射 (常见龙头)
                            fallback_map = {
                                "宁德时代": "300750", "比亚迪": "002594", "中际旭创": "300308",
                                "工业富联": "601138", "北方华创": "002371", "迈瑞医疗": "300760",
                                "隆基绿能": "601012", "药明康德": "603259", "科大讯飞": "002230"
                            }
                            if name in fallback_map:
                                codes.append(fallback_map[name])
                    
                    if codes:
                        sectors.append({
                            "name": s['name'],
                            "codes": list(set(codes)), # 去重
                            "stage": s.get('current_stage', ''),
                            "n_pos": s.get('n_shaped_position', ''),
                            "action": s.get('action', ''),
                            "risk": s.get('risk_level', '中'),
                            "catalysts": s.get('key_catalysts', []),
                            "risk_factors": s.get('risk_factors', [])
                        })
        
        print(f"已解析 {len(sectors)} 个赛道")
        return sectors

    def _load_cache_from_disk(self):
        """从磁盘加载缓存"""
        if os.path.exists(self.cache_file):
            try:
                with open(self.cache_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.cache = data.get('results')
                    self.cache_time = data.get('time', 0)
                    print(f"已加载本地缓存，时间: {time.ctime(self.cache_time)}")
            except Exception as e:
                print(f"加载缓存失败: {e}")

    def _save_cache_to_disk(self):
        """保存缓存到磁盘"""
        if self.cache:
            try:
                os.makedirs(os.path.dirname(self.cache_file), exist_ok=True)
                with open(self.cache_file, 'w', encoding='utf-8') as f:
                    json.dump({
                        'time': self.cache_time,
                        'results': self.cache
                    }, f, ensure_ascii=False, indent=2)
            except Exception as e:
                print(f"保存缓存失败: {e}")

    def get_status(self) -> Dict[str, Any]:
        """获取当前状态"""
        return {
            "is_initializing": self.is_initializing,
            "is_scanning": self.is_scanning,
            "has_cache": self.cache is not None,
            "cache_age": int(time.time() - self.cache_time) if self.cache_time else -1
        }

    def trigger_scan(self):
        """触发后台扫描"""
        if self.is_scanning or self.is_initializing: # 初始化时也不触发扫描
            return
            
        def run_scan():
            self.is_scanning = True
            try:
                results = []
                # 使用解析出的赛道进行扫描
                for sector in self.target_sectors:
                    try:
                        sector_result = self.analyze_sector(sector)
                        results.append(sector_result)
                    except Exception as e:
                        print(f"扫描板块 {sector['name']} 出错: {e}")
                        results.append({
                            "name": sector['name'],
                            "error": str(e),
                            "stocks": []
                        })
                
                # 更新缓存
                self.cache = results
                self.cache_time = time.time()
                self._save_cache_to_disk() # 保存到磁盘
            finally:
                self.is_scanning = False
                
        thread = threading.Thread(target=run_scan)
        thread.start()

    def scan_all(self) -> List[Dict[str, Any]]:
        """获取扫描结果 (带缓存)"""
        # 检查缓存
        if self.cache and (time.time() - self.cache_time < self.cache_duration):
            return self.cache

        # 如果没有缓存，或者缓存过期，触发后台扫描
        self.trigger_scan()
        
        # 如果有旧缓存，先返回旧缓存（避免等待）
        if self.cache:
            return self.cache
            
        # 如果什么都没有，返回空列表，前端会轮询状态
        return []

    def _map_stage_to_coordinate(self, stage):
        """将生命周期阶段映射到S曲线坐标 (x, y)"""
        if not stage: return 5, 5
        if "0-1" in stage or "导入" in stage: return 15, 15
        if "1-10" in stage or "成长" in stage: return 50, 50 # 陡峭区
        if "10-100" in stage or "成熟" in stage: return 85, 85 # 顶部平缓区
        return 5, 5

    def _calculate_ps(self, market_cap, revenue):
        """计算市销率 PS = 总市值 / 营业收入"""
        if not revenue or revenue == 0:
            return 999.0
        # 市值单位通常是元，revenue也是元
        return round(market_cap / revenue, 2)

    def _evaluate_0_to_1(self, code, name, info, fin_data):
        """
        0-1 阶段评分逻辑 (叙事 + 营收驱动)
        核心指标：PS (市销率), 营收增速, 换手率 (叙事热度)
        """
        score = 0
        reasons = []
        
        # 1. 营收增速 (权重 40%)
        rev_g = fin_data.get("revenue_growth", 0)
        if rev_g > 50:
            score += 40
            reasons.append("营收爆发 (>50%)")
        elif rev_g > 30:
            score += 30
            reasons.append("营收高增 (>30%)")
        elif rev_g > 15:
            score += 15
            reasons.append("营收稳增 (>15%)")
            
        # 2. PS 估值 (权重 30%)
        market_cap = info.get('market_cap', 0)
        revenue = fin_data.get('revenue_ttm', 0)
        ps = self._calculate_ps(market_cap, revenue)
        
        if 0 < ps < 10:
            score += 30
            reasons.append(f"PS低估 ({ps})")
        elif 10 <= ps < 20:
            score += 20
            reasons.append(f"PS合理 ({ps})")
        else:
            reasons.append(f"PS较高 ({ps})")
            
        # 3. 叙事热度 (换手率) (权重 30%)
        turnover = info.get('turnover_rate', 0)
        if turnover > 15:
            score += 30
            reasons.append(f"🔥叙事火热 (换手{turnover}%)")
        elif turnover > 8:
            score += 20
            reasons.append(f"关注度高 (换手{turnover}%)")
        elif turnover > 3:
            score += 10
        else:
            reasons.append(f"关注度低 (换手{turnover}%)")
        
        return {
            "score": score,
            "valuation_type": "PS",
            "valuation_val": ps,
            "growth_type": "营收增速",
            "growth_val": rev_g,
            "extra_metric": "换手率",
            "extra_val": turnover,
            "reasons": reasons
        }

    def _evaluate_1_to_100(self, code, name, info, fin_data):
        """
        1-100 阶段评分逻辑 (业绩 + PEG驱动)
        核心指标：PEG, 净利润增速, ROE (质量)
        """
        score = 0
        reasons = []
        
        # 1. 净利润增速 (权重 30%)
        prof_g = fin_data.get("profit_growth", 0)
        if prof_g > 30:
            score += 30
            reasons.append("利润高增 (>30%)")
        elif prof_g > 15:
            score += 20
            reasons.append("利润稳增 (>15%)")
        elif prof_g > 0:
            score += 10
            reasons.append("利润正增")
            
        # 2. PEG 估值 (权重 40%)
        pe = info.get('pe', 0)
        pb = info.get('pb', 0)
        peg = self.fetcher.calculate_peg(pe, prof_g)
        
        if 0 < peg < 0.8:
            score += 40
            reasons.append(f"PEG低估 ({peg})")
        elif 0.8 <= peg <= 1.2:
            score += 30
            reasons.append(f"PEG合理 ({peg})")
        elif 1.2 < peg < 2.0:
            score += 10
            reasons.append(f"PEG略高 ({peg})")
            
        # 3. ROE 质量 (权重 30%)
        roe = self.fetcher.calculate_roe(pe, pb)
        if roe > 20:
            score += 30
            reasons.append(f"ROE优秀 ({roe}%)")
        elif roe > 10:
            score += 20
            reasons.append(f"ROE良好 ({roe}%)")
        elif roe > 5:
            score += 10
            
        return {
            "score": score,
            "valuation_type": "PEG",
            "valuation_val": peg,
            "growth_type": "利润增速",
            "growth_val": prof_g,
            "extra_metric": "ROE",
            "extra_val": roe,
            "reasons": reasons
        }

    def analyze_sector(self, sector_info: Dict[str, Any]) -> Dict[str, Any]:
        """分析单个板块 (结合方法论 - 双模态评估)"""
        sector_name = sector_info['name']
        stock_codes = sector_info['codes']
        stage = sector_info.get('stage', '')
        
        # 判定评估模式
        is_0_to_1 = "0-1" in stage or "导入" in stage or "概念" in stage
        eval_mode = "narrative" if is_0_to_1 else "performance"
        
        # 计算赛道在S曲线上的坐标
        s_curve_x, s_curve_y = self._map_stage_to_coordinate(stage)
        
        # 1. 战略层：基本面体检
        stock_details = []
        total_score = 0
        valid_stocks = 0
        
        for code in stock_codes:
            # 获取基础信息 (优先从快照取，没有则实时取)
            info = self.market_snapshot.get(code)
            if not info:
                info = self.fetcher.get_stock_info(code)
            
            if not info:
                continue
                
            name = info.get("name", code)
            price = info.get("price", 0)
            
            # 获取财务数据
            fin = self.fetcher.get_stock_financials(code)
            
            # === 双模态评估的核心分支 ===
            if eval_mode == "narrative":
                eval_result = self._evaluate_0_to_1(code, name, info, fin)
            else:
                eval_result = self._evaluate_1_to_100(code, name, info, fin)
                
            # 获取技术指标 (用于波段信号，不影响基本面打分)
            df = self.fetcher.get_history_with_indicators(code)
            signal_text = "⚪ 观望"
            signal_type = "neutral"
            trend = "flat"
            ma20 = 0
            rsi = 50
            
            if not df.empty:
                last_bar = df.iloc[-1]
                ma20 = last_bar.get("MA20", 0)
                ma60 = last_bar.get("MA60", 0)
                rsi = last_bar.get("RSI14", 50)
                
                # 简单趋势
                if price > ma60: trend = "up"
                elif price < ma60: trend = "down"
                
                # 简单信号 (复用之前的逻辑)
                if price > ma60 and (price < ma20 * 1.05) and (price > ma60 * 0.95) and rsi < 55:
                    signal_type = "buy"
                    signal_text = "✅ C点买入"
                elif rsi > 80:
                    signal_type = "sell"
                    signal_text = "⚠️ 超买预警"

            # 组装个股数据
            stock_item = {
                "code": code,
                "name": name,
                "price": price,
                "trend": trend,
                "ma20": round(ma20, 2),
                "rsi": round(rsi, 1),
                "score": eval_result['score'],
                "reasons": eval_result['reasons'],
                "signal_type": signal_type,
                "signal_text": signal_text,
                # 动态列数据
                "valuation_label": eval_result['valuation_type'],
                "valuation_value": eval_result['valuation_val'],
                "growth_label": eval_result['growth_type'],
                "growth_value": round(eval_result['growth_val'], 1),
                "extra_label": eval_result.get('extra_metric', ''),
                "extra_value": round(eval_result.get('extra_val', 0), 1)
            }
            stock_details.append(stock_item)
            
            total_score += eval_result['score']
            valid_stocks += 1
            
        # 板块整体评分
        sector_score = round(total_score / valid_stocks, 1) if valid_stocks > 0 else 0
        
        return {
            "name": sector_name,
            "stage": stage,
            "eval_mode": eval_mode, # 告诉前端用什么模式渲染
            "score": sector_score,
            "s_curve_x": s_curve_x,
            "s_curve_y": s_curve_y,
            "n_pos": sector_info.get('n_pos', ''),
            "action": sector_info.get('action', ''),
            "stocks": stock_details
        }
