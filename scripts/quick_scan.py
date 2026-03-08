import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.core.swing_scanner import SwingScanner
import time

def run():
    print("初始化扫描器 (快速模式)...")
    scanner = SwingScanner()
    
    # 等待初始化
    while scanner.is_initializing:
        time.sleep(0.5)
    
    sectors = scanner.target_sectors
    print(f"共发现 {len(sectors)} 个赛道，选取前 5 个进行快速扫描...")
    
    # 只取前5个
    target_sectors = sectors[:5]
    
    results = []
    for i, sector in enumerate(target_sectors):
        print(f"正在扫描: {sector['name']}...", end='', flush=True)
        try:
            res = scanner.analyze_sector(sector)
            results.append(res)
            print(" 完成")
        except Exception as e:
            print(f" 失败: {e}")
            
    # 保存缓存
    scanner.cache = results
    scanner.cache_time = time.time()
    scanner._save_cache_to_disk()
    print(f"快速扫描完成，已保存到 {scanner.cache_file}")

if __name__ == "__main__":
    run()
