docker run --name filter_nginx  -p 8008:80 -v /home/ShareFilter/static:/home/ShareFilter/static  -v /home/ShareFilter/conf/stock-nginx.conf:/etc/nginx/conf.d/stock-nginx.conf -d nginx
