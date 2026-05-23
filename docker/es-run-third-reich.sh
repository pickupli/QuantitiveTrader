docker run -d --name es -p 9200:9200 -p 9300:9300   --restart=always -e "discovery.type=single-node"  elasticsearch:8.4.3
