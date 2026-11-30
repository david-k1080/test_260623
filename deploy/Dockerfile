# 정적 리포트를 nginx 로 서빙하는 이미지
FROM nginx:1.27-alpine

COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY index.html robots.txt favicon.svg /usr/share/nginx/html/
COPY assets /usr/share/nginx/html/assets

# .htpasswd 는 이미지에 넣지 않고 실행할 때 마운트합니다 (docker-compose.yml 참고)
EXPOSE 80
