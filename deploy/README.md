# 영수증 분석 대시보드·리포트 — 배포 안내

정적 파일로만 이루어진 사이트입니다(탐색형 대시보드 또는 읽기용 리포트). 서버에서 따로 실행되는 프로그램은 없고, 외부 서비스(CDN, 폰트, 분석 도구)를 쓰지 않습니다.
구매 내역이 담긴 **개인 데이터 문서**이므로 아래 "보안 체크리스트"를 꼭 확인하세요.

## 구성

```
index.html            화면 뼈대
assets/data.js        영수증 데이터 (개인 구매 내역이 담긴 파일)   ← 대시보드
assets/app.css, charts.js, app.js   스타일·차트·화면 로직 (라이트/다크 자동)   ← 대시보드
assets/report.css, report.js        리포트(읽기용) 스타일·툴팁          ← 리포트 패키지일 때
favicon.svg, robots.txt
nginx.conf            nginx 설정 (비밀번호 보호, 검색엔진 차단, 보안 헤더)
Dockerfile, docker-compose.yml
```

## 빠른 시작 (Docker)

1. 이 폴더를 서버로 옮깁니다.
2. 접속용 비밀번호 파일을 만듭니다 (`아이디`와 비밀번호는 직접 정하세요).

   ```bash
   docker run --rm httpd:2.4-alpine htpasswd -nbB 아이디 '비밀번호' > .htpasswd
   ```

   Docker 없이 만들려면: `printf '아이디:%s\n' "$(openssl passwd -apr1)" > .htpasswd`

3. 실행합니다.

   ```bash
   docker compose up -d --build
   ```

4. 서버 안에서 `http://127.0.0.1:8080` 으로 열립니다. 바깥에 공개하려면 아래처럼 **HTTPS 리버스 프록시**를 앞에 두세요.
   (compose 는 일부러 `127.0.0.1` 에만 포트를 엽니다.)

### Caddy 로 HTTPS 붙이기 (예시)

```
report.example.com {
    reverse_proxy 127.0.0.1:8080
}
```

도메인의 DNS 를 서버로 향하게 하면 Caddy 가 인증서를 자동으로 받습니다.
nginx + certbot 을 쓰는 경우에는 `proxy_pass http://127.0.0.1:8080;` 로 연결하고, 이때 `nginx.conf` 의 `Strict-Transport-Security` 주석을 풀어주세요.

## Docker 없이 기존 nginx 에 올리기

1. `index.html`, `assets/`, `favicon.svg`, `robots.txt` 만 웹 루트(예: `/var/www/report`)에 복사합니다.
   `.htpasswd` 는 **웹 루트 밖**(예: `/etc/nginx/.htpasswd`)에 두세요.
   (`nginx.conf` 는 허용 목록 방식이라 웹 루트에 다른 파일이 섞여 있어도 위 네 가지 외에는 404 로 막지만, 비밀번호 파일은 처음부터 밖에 두는 것이 안전합니다.)
2. `nginx.conf` 의 `server { ... }` 블록을 사이트 설정으로 가져가 `root` 와 `.htpasswd` 경로를 맞춥니다.
3. `sudo nginx -t && sudo systemctl reload nginx`

## 로컬에서 미리보기 (비밀번호·헤더 없음)

```bash
python3 -m http.server 8000     # 이 폴더에서 실행 → http://localhost:8000
```

`index.html` 을 더블클릭해서 열어도 보입니다(툴팁 포함). 대시보드는 데이터를 `data.js` 로 불러오기 때문에 `file://` 로 열어도 동작합니다.

## 리포트 다시 만들기

영수증 데이터가 바뀌면 분석 코드로 다시 생성합니다.

```bash
python3 -I receipt_parser/parse_receipts.py <OCR 텍스트 폴더> <결과 폴더>
python3 -I receipt_parser/analyze.py        <결과 폴더>       metrics.json
python3 -I dashboard/build_dashboard.py     <결과 폴더>       dash/        # 탐색형 대시보드 사이트 생성
python3 -I receipt_parser/build_report.py   metrics.json      site/        # 읽기용 리포트 사이트 생성
python3 -I receipt_parser/build_report.py   metrics.json      report.html  # 리포트를 파일 하나짜리(.html)로
```

폴더를 지정하면 배포에 필요한 파일이 모두 만들어집니다. 대시보드는 `assets/data.js` 하나에 데이터가 들어 있어서
(약 200KB, gzip 약 75KB) 이 파일만 바꿔도 내용이 갱신됩니다.

## 보안 체크리스트

- [ ] 비밀번호 보호(`.htpasswd`)를 켠 상태로 공개한다. 비밀번호를 넣지 않은 채 인터넷에 열지 않는다.
- [ ] HTTPS 로만 서비스한다 (Basic 인증은 HTTPS 가 아니면 비밀번호가 평문으로 오갑니다).
- [ ] `.htpasswd`, `index.html`, OCR 텍스트, CSV 를 Git 저장소·공개 버킷에 올리지 않는다 (`deploy/.gitignore` 에 이미 제외됨).
- [ ] 접속 로그에 개인정보가 남는 것이 싫다면 `access_log off;` 를 설정한다.
- [ ] 더 이상 필요 없으면 서버에서 파일과 컨테이너를 삭제한다.

## 문제 해결

| 증상 | 원인과 해결 |
|---|---|
| 접속하면 401 | 정상입니다. 만든 아이디와 비밀번호를 입력하세요. |
| `.htpasswd` 마운트 오류 | 파일이 없으면 Docker 가 같은 이름의 폴더를 만듭니다. 폴더를 지우고 파일로 다시 만드세요. |
| 마우스 오버 툴팁이 안 나오거나 화면이 비어 있음 | `assets/*.js` 가 막혔는지 확인하세요. CSP 를 바꿨다면 `script-src 'self'` 가 있어야 합니다. |
| 대시보드에서 설정(테마, 필터)이 저장되지 않음 | 브라우저가 localStorage 를 막은 경우입니다(시크릿 창 등). 동작에는 영향이 없습니다. |
| 차트가 모바일에서 잘림 | 정상입니다. 넓은 차트는 좌우로 밀어서 볼 수 있습니다. |
