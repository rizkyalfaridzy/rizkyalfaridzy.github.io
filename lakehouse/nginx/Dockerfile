FROM node:24-alpine AS layar
WORKDIR /kode
COPY loket/layar/package.json loket/layar/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY loket/layar/ ./
RUN npm run build

FROM nginx:1.30.9-alpine
# perbaikan celah untuk paket Alpine yang keluar setelah image dasarnya dibuat
RUN apk upgrade --no-cache
COPY nginx/nginx.conf /etc/nginx/nginx.conf
COPY nginx/rumah.conf.template /etc/nginx/templates/rumah.conf.template
COPY nginx/pengaman.inc nginx/teruskan.inc nginx/periksa.inc /etc/nginx/rumah/
COPY --from=layar /kode/dist /usr/share/nginx/html
USER nginx
