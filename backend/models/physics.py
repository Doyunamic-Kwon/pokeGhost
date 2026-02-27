import math
import random
import numpy as np

class GhostWalkerPhysics:
    def __init__(self):
        # 모드별 타겟 속도 (km/h) 및 특성
        self.modes = {
            'walk': {'mu': 5.0, 'sigma': 1.0, 'latency_range': (20, 50)},
            'run': {'mu': 10.0, 'sigma': 2.0, 'latency_range': (20, 40)},
            'cycle': {'mu': 20.0, 'sigma': 5.0, 'latency_range': (10, 30)},
            'car': {'mu': 45.0, 'sigma': 10.0, 'latency_range': (10, 20)}
        }
        self.current_mode = 'walk'
        
        # 현재 상태
        self.current_heading = 0.0 # degree

    def set_mode(self, mode):
        if mode in self.modes:
            self.current_mode = mode

    def apply_gaussian_jitter(self, lat, lon):
        """
        고정 상태에서도 발생해야 하는 미세한 GPS 흔들림 적용 (안티 체트 A)
        지구 반지름 약 6378km 기준, 1도 위도는 약 111km이므로
        0.00001 도는 약 1.1m의 오차를 나타냅니다.
        """
        sigma_deg = 0.000005 # 약 0.5 미터 정도의 표준 편차
        ep_lat = np.random.normal(0, sigma_deg)
        ep_lon = np.random.normal(0, sigma_deg)
        return lat + ep_lat, lon + ep_lon

    def calculate_natural_turning(self, target_heading, current_heading, max_turn_rate_per_sec):
        """
        조이스틱 방향 변경 시 즉각적으로 꺾이지 않고 곡선 형태로 보간 (안티 체트 B)
        """
        # 가장 짧은 회전 각을 구함
        delta = (target_heading - current_heading + 180) % 360 - 180
        
        # 최대 회전 반경 내에서만 이동
        if abs(delta) <= max_turn_rate_per_sec:
            new_heading = target_heading
        else:
            step = max_turn_rate_per_sec if delta > 0 else -max_turn_rate_per_sec
            new_heading = (current_heading + step) % 360
            
        return new_heading

    def simulate_human_latency(self):
        """
        조이스틱 입력과 이동 좌표 사이에 인위적인 프레임 무빙이나 딜레이 생성 (안티 체트 C)
        (이 값은 브릿지에서 실제 딜레이로 사용)
        """
        latency_min, latency_max = self.modes[self.current_mode]['latency_range']
        delay_ms = random.uniform(latency_min, latency_max)
        return delay_ms / 1000.0 # 초 단위 변환

    def update_position(self, lat, lon, joystick_vector_x, joystick_vector_y, dt):
        """
        조이스틱의 x, y 벡터와 dt(시간 변화량)를 이용해 새 좌표를 계산
        """
        # x, y 벡터로부터 각도와 강도 계산
        r = math.hypot(joystick_vector_x, joystick_vector_y)
        if r == 0:
            # 이동이 없으면 지터링만 처리하여 리턴
            return self.apply_gaussian_jitter(lat, lon)
        
        target_heading = math.degrees(math.atan2(joystick_vector_x, joystick_vector_y))
        
        # 1. 자연스러운 회전 처리
        # 모드별로 회전 반경이 다를 수 있지만 일단 90도/sec 적용
        self.current_heading = self.calculate_natural_turning(target_heading, self.current_heading, 90.0 * dt)
        
        # 2. 이동 거리 계산 (속도 Jitter 적용)
        mu = self.modes[self.current_mode]['mu']
        sigma = self.modes[self.current_mode]['sigma']
        # 현재 속도를 정규분포를 통해 흔들리게 함, 음수는 0 처리
        current_speed_kmh = max(0, np.random.normal(mu, sigma)) 
        
        # 거리에 대한 도 단위 변환 (단순화: 위도 1도=111.32km)
        distance_km = current_speed_kmh * (dt / 3600.0) # dt는 초 단위
        distance_deg = distance_km / 111.32
        
        rad_heading = math.radians(self.current_heading)
        new_lat = lat + distance_deg * math.cos(rad_heading)
        new_lon = lon + distance_deg * math.sin(rad_heading) # 경도 폭은 코사인 보정이 필요하지만 임시로 단순화
        
        # 3. 보정된 위치에 최종 노이즈 적용
        final_lat, final_lon = self.apply_gaussian_jitter(new_lat, new_lon)
        return final_lat, final_lon
