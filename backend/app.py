from flask import Flask, jsonify, request, render_template
from models.physics import GhostWalkerPhysics
from bridge.xcode_injector import XcodeInjector
import time

app = Flask(__name__, template_folder='../frontend', static_folder='../frontend/static')
physics_engine = GhostWalkerPhysics()
xcode_injector = XcodeInjector()

# 현재 상태 (모의 시스템)
current_state = {
    'lat': 37.5665,
    'lon': 126.9780,
    'mode': 'walk'
}

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/mode', methods=['POST'])
def update_mode():
    data = request.json
    mode = data.get('mode', 'walk')
    physics_engine.set_mode(mode)
    current_state['mode'] = mode
    return jsonify({"status": "success", "mode": mode})

@app.route('/api/move', methods=['POST'])
def move_joystick():
    # 조이스틱에서 오는 벡터 (x,y는 -1~1 사이)
    data = request.json
    vector_x = data.get('x', 0.0)
    vector_y = data.get('y', 0.0)
    dt = data.get('dt', 0.1) # 루프 주기 (예: 100ms)

    # 1. Physics Engine을 거쳐 새 좌표 생성
    new_lat, new_lon = physics_engine.update_position(
        current_state['lat'], current_state['lon'], vector_x, vector_y, dt
    )
    
    current_state['lat'] = new_lat
    current_state['lon'] = new_lon
    
    # 2. Human-like Latency 가져오기
    delay = physics_engine.simulate_human_latency()
    
    # 3. Xcode Location Simulation으로 연동 (GPX 파일 오버라이트)
    xcode_injector.update_location(new_lat, new_lon)

    return jsonify({
        "status": "success", 
        "lat": new_lat, 
        "lon": new_lon,
        "human_latency": delay
    })

if __name__ == '__main__':
    app.run(debug=True, port=8000)
