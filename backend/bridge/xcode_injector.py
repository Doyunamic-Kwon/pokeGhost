import os
import datetime

class XcodeInjector:
    def __init__(self, gpx_file_path=None):
        """
        초기화 시 데스크탑이나 프로젝트 내 특정 gpx 파일을 타겟으로 잡습니다.
        """
        if gpx_file_path is None:
            # 기본 경로: 프로젝트 루트의 Location.gpx
            current_dir = os.path.dirname(os.path.abspath(__file__))
            self.gpx_file_path = os.path.join(current_dir, '..', '..', 'Location.gpx')
        else:
            self.gpx_file_path = gpx_file_path

    def update_location(self, lat, lon):
        """
        주어진 위/경도(lat, lon)로 GPX 파일을 덮어씁니다.
        원자적 쓰기(Atomic Write) 패턴을 사용하여 Xcode가 파일이 깨진 상태로 파싱하는 것을 최대한 방지합니다.
        """
        # 현재 ISO-8601 시각 생성 (Z - UTC 기준)
        now_time = datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')
        
        gpx_content = f"""<?xml version="1.0" encoding="UTF-8" ?>
<gpx version="1.1" creator="GhostWalker"
     xmlns="http://www.topografix.com/GPX/1/1"
     xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
     xsi:schemaLocation="http://www.topografix.com/GPX/1/1 http://www.topografix.com/GPX/1/1/gpx.xsd">
    <wpt lat="{lat:.6f}" lon="{lon:.6f}">
        <time>{now_time}</time>
        <name>Ghost Walker Target</name>
    </wpt>
</gpx>
"""
        
        tmp_file = f"{self.gpx_file_path}.tmp"
        
        try:
            # 임시 파일에 쓰기
            with open(tmp_file, 'w', encoding='utf-8') as f:
                f.write(gpx_content)
                f.flush()
                # 버퍼를 디스크로 강제 출력 (OS 레벨 캐시 방지)
                os.fsync(f.fileno()) 
            
            # 원본 파일로 원자적 교체 (os.replace는 원자적 동작 보장)
            os.replace(tmp_file, self.gpx_file_path)
            # print(f"Successfully injected location: {lat}, {lon}") # 디버그용
            
        except Exception as e:
            print(f"Error updating GPX file: {e}")
            if os.path.exists(tmp_file):
                os.remove(tmp_file)

# 테스팅
if __name__ == "__main__":
    injector = XcodeInjector()
    injector.update_location(37.5665, 126.9780)
