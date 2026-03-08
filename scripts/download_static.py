"""
静态资源下载脚本
当CDN不稳定时，运行此脚本将 JS/CSS 资源下载到本地
"""
import os
import requests

def download_file(url, local_path):
    print(f"Downloading {url} to {local_path}...")
    try:
        r = requests.get(url)
        if r.status_code == 200:
            os.makedirs(os.path.dirname(local_path), exist_ok=True)
            with open(local_path, 'wb') as f:
                f.write(r.content)
            print("Success!")
        else:
            print(f"Failed: {r.status_code}")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    static_dir = os.path.join(base_dir, "web", "static")
    
    resources = [
        ("https://lib.baomitu.com/twitter-bootstrap/5.1.3/css/bootstrap.min.css", "css/bootstrap.min.css"),
        ("https://lib.baomitu.com/Chart.js/3.7.0/chart.min.js", "js/chart.min.js"),
        ("https://cdn.bootcdn.net/ajax/libs/echarts/5.4.3/echarts.min.js", "js/echarts.min.js")
    ]
    
    for url, path in resources:
        download_file(url, os.path.join(static_dir, path))
