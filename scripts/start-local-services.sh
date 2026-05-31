#!/bin/bash
# 启动本地化服务（Neo4j + Qdrant）

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

echo "启动 mirofish_zeplocal 本地化服务..."
echo "项目根目录: $PROJECT_ROOT"

cd "$PROJECT_ROOT"

# 检查 docker-compose.local.yml 是否存在
if [ ! -f "docker-compose.local.yml" ]; then
    echo "❌ 错误: docker-compose.local.yml 不存在"
    exit 1
fi

# 启动服务
echo "启动 Neo4j 和 Qdrant..."
docker-compose -f docker-compose.local.yml up -d

# 等待服务就绪
echo "等待服务启动..."
sleep 5

# 检查服务状态
echo "检查服务状态..."
docker-compose -f docker-compose.local.yml ps

echo ""
echo "本地化服务启动完成！"
echo ""
echo "服务访问地址："
echo "  - Neo4j Browser: http://localhost:7474"
echo "  - Neo4j Bolt: bolt://localhost:7687"
echo "  - Qdrant API: http://localhost:6333"
echo "  - Qdrant Dashboard: http://localhost:6333/dashboard"
echo ""
echo "默认凭据："
echo "  - Neo4j 用户名: neo4j"
echo "  - Neo4j 密码: mirofish_zeplocal"
echo ""
echo "停止服务: docker-compose -f docker-compose.local.yml down"
echo "查看日志: docker-compose -f docker-compose.local.yml logs -f"
