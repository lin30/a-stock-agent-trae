import sys
import os
import json
import time

# Add project root to path
sys.path.insert(0, os.path.abspath('.'))

from src.core.swing_scanner import SwingScanner

def test_scanner():
    print("Initializing SwingScanner...")
    scanner = SwingScanner()
    
    # Wait for async init
    print("Waiting for sector parsing...")
    time.sleep(2) 
    
    # Mock some data if needed, or just let it fetch if network is available
    # We will pick one sector from each category manually to test analyze_sector
    
    # 1. Test 0-1 Sector (Narrative)
    sector_0_1 = {
        "name": "Test 0-1 Sector",
        "codes": ["300750"], # Ningde Times (just as a placeholder, actually it's mature but let's pretend)
        "stage": "0-1 导入期",
        "n_pos": "底部",
        "action": "布局",
        "catalysts": [],
        "risk_factors": []
    }
    
    print("\n--- Testing 0-1 Sector Analysis ---")
    result_0_1 = scanner.analyze_sector(sector_0_1)
    print(json.dumps(result_0_1, indent=2, ensure_ascii=False))
    
    # Check if correct fields are present
    if result_0_1['eval_mode'] == 'narrative':
        print("PASS: Eval mode is narrative")
    else:
        print("FAIL: Eval mode should be narrative")
        
    if 'valuation_label' in result_0_1['stocks'][0] and result_0_1['stocks'][0]['valuation_label'] == 'PS':
        print("PASS: Valuation label is PS")
    else:
        print("FAIL: Valuation label should be PS")
        
    if 'extra_label' in result_0_1['stocks'][0] and result_0_1['stocks'][0]['extra_label'] == '换手率':
        print("PASS: Extra label is 换手率")
    else:
        print("FAIL: Extra label should be 换手率")

    # 2. Test 1-100 Sector (Performance)
    sector_1_100 = {
        "name": "Test 1-100 Sector",
        "codes": ["600519"], # Moutai
        "stage": "1-100 成熟期",
        "n_pos": "主升",
        "action": "持仓",
        "catalysts": [],
        "risk_factors": []
    }
    
    print("\n--- Testing 1-100 Sector Analysis ---")
    result_1_100 = scanner.analyze_sector(sector_1_100)
    print(json.dumps(result_1_100, indent=2, ensure_ascii=False))
    
    # Check if correct fields are present
    if result_1_100['eval_mode'] == 'performance':
        print("PASS: Eval mode is performance")
    else:
        print("FAIL: Eval mode should be performance")
        
    if 'valuation_label' in result_1_100['stocks'][0] and result_1_100['stocks'][0]['valuation_label'] == 'PEG':
        print("PASS: Valuation label is PEG")
    else:
        print("FAIL: Valuation label should be PEG")

    if 'extra_label' in result_1_100['stocks'][0] and result_1_100['stocks'][0]['extra_label'] == 'ROE':
        print("PASS: Extra label is ROE")
    else:
        print("FAIL: Extra label should be ROE")

if __name__ == "__main__":
    test_scanner()
