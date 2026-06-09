/**
 * 웹 브라우저 DOM 객체 로드가 완료되면 실시간 이벤트를 리스닝
 */
document.addEventListener("DOMContentLoaded", () => {
    const input = document.getElementById("searchInput"); // 검색 입력창
    const box = document.getElementById("suggestionBox"); // 자동완성 드롭다운 박스
    let timer = null; // 서버 연속 호출을 방지하기 위한 디바운싱 타이머 디바이스

    // 사용자가 타이핑을 할 때마다 실시간으로 반응하는 감지 센서
    input.addEventListener("input", () => {
        clearTimeout(timer); // 이전 타이핑 타이머를 리셋하여 서버 폭주 방지
        const q = input.value.trim(); // 앞뒤 공백 제거

        // 글자가 완전히 다 지워지면 드롭다운 목록을 즉시 숨김
        if (q.length < 1) {
            box.style.display = "none";
            return;
        }

        // 사용자가 입력을 멈추고 0.15초가 지나면 백엔드 API에 요청 전송
        timer = setTimeout(async () => {
            try {
                // 입력한 검색어가 담긴 엔드포인트 호출 및 패치
                const res = await fetch(`/autocomplete?q=${encodeURIComponent(q)}`);
                const data = await res.json();

                box.innerHTML = ""; // 기존에 쌓여있던 옛날 검색 결과 리스트 초기화

                // 검색된 곡이 단 한 곡도 없다면 창을 열지 않고 리턴
                if (data.length === 0) {
                    box.style.display = "none";
                    return;
                }

                // 관련 있는 모든 곡의 행 데이터를 드롭다운 내부 엘리먼트로 동적 생성
                data.forEach(item => {
                    const div = document.createElement("div");
                    div.className = "cyber-item"; // 스타일링 적용 클래스 부여

                    // 곡 제목과 가수를 나누어서 눈에 띄게 구성
                    div.innerHTML = `
                        <span style="font-weight: 700; color: #1e2022;">${item.title}</span>
                        <span style="font-size: 0.85rem; color: #8a9096; margin-left: 8px;">by ${item.singer}</span>
                    `;

                    // 드롭다운 스크롤 목록에서 특정 곡을 마우스로 클릭했을 때의 전환 액션
                    div.addEventListener("click", () => {
                        box.style.display = "none"; // 자동완성 창을 닫음
                        window.location.href = `/?id=${item.id}`; // 해당 곡의 아이디 주소로 쿼리 이동 (화면 리로드)
                    });

                    box.appendChild(div); // 조립된 행 아이템을 드롭다운 상자에 추가
                });

                box.style.display = "block"; // 완성된 모든 검색 리스트 화면에 노출
            } catch (err) {
                console.error("실시간 통신 장애 에러 감지:", err);
            }
        }, 150);
    });

    // 검색창 내부가 아닌 웹 화면의 빈 배경 공간을 마우스로 클릭하면 드롭다운 박스 닫기
    document.addEventListener("click", (e) => {
        if (!input.contains(e.target) && !box.contains(e.target)) {
            box.style.display = "none";
        }
    });
});