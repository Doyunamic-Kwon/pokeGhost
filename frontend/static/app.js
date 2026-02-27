document.addEventListener('DOMContentLoaded', () => {
    // --- Elements ---
    const latDisplay = document.getElementById('lat-display');
    const lonDisplay = document.getElementById('lon-display');
    const latencyDisplay = document.getElementById('latency-display');
    const modeRadios = document.querySelectorAll('input[name="mode"]');
    const btnRecenter = document.getElementById('btn-recenter');

    // --- State ---
    let currentX = 0;
    let currentY = 0;
    let isMoving = false;
    let moveInterval = null;
    const UPDATE_RATE_MS = 100; // 백엔드로 전송할 주기

    // --- Keyboard State ---
    const keysPressed = {};

    // --- Nipple.js Joystick Setup ---
    const options = {
        zone: document.getElementById('zone_joystick'),
        color: '#3b82f6',
        size: 120, // 픽셀 기준 크기
        mode: 'static',
        position: { left: '50%', top: '50%' },
        restOpacity: 0.5
    };

    const joystick = nipplejs.create(options);

    // --- Joystick Events ---
    joystick.on('start', () => {
        isMoving = true;
        startMoving();
    });

    joystick.on('end', () => {
        isMoving = false;
        currentX = 0;
        currentY = 0;
        stopMoving();

        // 정지 상태(지터링) 업데이트를 위해 0벡터 한 번 전송
        sendMoveData(0, 0);
    });

    joystick.on('move', (evt, data) => {
        if (!data || !data.vector) return;
        // nipplejs의 y벡터는 하단이 양수이므로, 수학적 좌표계(위가 양수)에 맞게 뒤집어 줌
        currentX = data.vector.x;
        currentY = -data.vector.y;
    });

    // --- API Communication ---
    function startMoving() {
        if (moveInterval) clearInterval(moveInterval);
        moveInterval = setInterval(() => {
            if (isMoving) {
                sendMoveData(currentX, currentY);
            }
        }, UPDATE_RATE_MS);
    }

    function stopMoving() {
        if (moveInterval) {
            clearInterval(moveInterval);
            moveInterval = null;
        }
    }

    async function sendMoveData(vecX, vecY) {
        try {
            const response = await fetch('/api/move', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    x: vecX,
                    y: vecY,
                    dt: UPDATE_RATE_MS / 1000.0
                })
            });

            const data = await response.json();
            if (data.status === 'success') {
                updateUI(data.lat, data.lon, data.human_latency);
            }
        } catch (error) {
            console.error('Failed to send move data:', error);
            document.querySelector('.dot').classList.remove('online');
        }
    }

    async function changeMode(modeStr) {
        try {
            await fetch('/api/mode', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ mode: modeStr })
            });
        } catch (error) {
            console.error('Failed to change mode:', error);
        }
    }

    // --- UI Updates & Event Listeners ---
    function updateUI(lat, lon, latency) {
        // 소수점 6자리까지 표현하여 자연스러운 흔들림 표시
        latDisplay.innerText = lat.toFixed(6);
        lonDisplay.innerText = lon.toFixed(6);

        // 지연시간 밀리초 표기
        latencyDisplay.innerText = `${Math.round(latency * 1000)} ms`;

        // 통신 성공 표시
        document.querySelector('.dot').classList.add('online');
    }

    modeRadios.forEach(radio => {
        radio.addEventListener('change', (e) => {
            if (e.target.checked) {
                changeMode(e.target.value);
            }
        });
    });

    btnRecenter.addEventListener('click', () => {
        // 서버 측 초기 포지션으로 리셋하는 API가 있다면 호출! 
        // 우선은 UI 적으로만 리셋 버튼 클릭 이벤트 명시
        console.log("Recenter clicked");
    });

    // --- Keyboard Support ---
    window.addEventListener('keydown', (e) => {
        const key = e.key.toLowerCase();
        if (['w', 'a', 's', 'd', 'arrowup', 'arrowdown', 'arrowleft', 'arrowright'].includes(key)) {
            keysPressed[key] = true;
            updateMovementFromKeys();
        }
    });

    window.addEventListener('keyup', (e) => {
        const key = e.key.toLowerCase();
        if (['w', 'a', 's', 'd', 'arrowup', 'arrowdown', 'arrowleft', 'arrowright'].includes(key)) {
            keysPressed[key] = false;
            updateMovementFromKeys();
        }
    });

    function updateMovementFromKeys() {
        let x = 0;
        let y = 0;

        if (keysPressed['w'] || keysPressed['arrowup']) y += 1;
        if (keysPressed['s'] || keysPressed['arrowdown']) y -= 1;
        if (keysPressed['a'] || keysPressed['arrowleft']) x -= 1;
        if (keysPressed['d'] || keysPressed['arrowright']) x += 1;

        // 조이스틱 입력과 키보드 입력이 겹칠 수 있으나, 가장 최근 입력이 덮어씌움
        if (x !== 0 || y !== 0) {
            // 벡터 정규화 (대각선 이동 속도 보정)
            const length = Math.sqrt(x * x + y * y);
            currentX = x / length;
            currentY = y / length;

            if (!isMoving) {
                isMoving = true;
                startMoving();
            }
        } else {
            // 입력이 없으면 정지. 
            // (만약 조이스틱을 아직 누르고 있다면 조이스틱의 move 이벤트가 다시 currentX, Y를 덮어씀)
            if (isMoving) {
                isMoving = false;
                currentX = 0;
                currentY = 0;
                stopMoving();
                sendMoveData(0, 0); // Jittering을 위해 0벡터 서버 전송
            }
        }
    }
});
