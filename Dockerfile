FROM node:20-alpine
WORKDIR /app
COPY packages/iotpay-mcp-npm/package.json ./
COPY packages/iotpay-mcp-npm/bin/iotpay-mcp.mjs ./bin/iotpay-mcp.mjs
ENTRYPOINT ["node", "/app/bin/iotpay-mcp.mjs"]
