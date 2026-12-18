"""在樹莓派上啟動 GPIO17 蜂鳴器接收端。"""
from buzzer import main

if __name__ == "__main__":
    print('預設監控網址 http://127.0.0.1:8080/ （若埠被占用，以 Windows 的 pc_client.py 顯示網址為準）', flush=True)
    main()
