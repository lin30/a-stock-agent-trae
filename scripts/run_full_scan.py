import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.core.swing_scanner import SwingScanner
import time
import json

def run():
    print("初始化扫描器...")
    scanner = SwingScanner()
    
    # 等待初始化
    while scanner.is_initializing:
        print("等待赛道解析...", end='\r')
        time.sleep(1)
    print("\n赛道解析完成。")
    
    sectors = scanner.target_sectors
    print(f"共发现 {len(sectors)} 个赛道，开始全量扫描...")
    
    results = []
    total = len(sectors)
    
    for i, sector in enumerate(sectors):
        print(f"[{i+1}/{total}] 正在扫描: {sector['name']}...", end='', flush=True)
        try:
            # 直接调用同步分析方法
            res = scanner.analyze_sector(sector)
            results.append(res)
            print(" 完成")
        except Exception as e:
            print(f" 失败: {e}")
            
    # 保存缓存
    scanner.cache = results
    scanner.cache_time = time.time()
    scanner._save_cache_to_disk()
    print(f"全量扫描完成，已保存到 {scanner.cache_file}")

if __name__ == "__main__":
    run()
