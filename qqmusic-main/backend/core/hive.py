from pyhive import hive
from django.conf import settings
from contextlib import contextmanager
from typing import List, Dict, Any, Optional, Generator
from .clear import data_alive  
import json
import logging
from datetime import datetime

logger = logging.getLogger(__name__)
_mock_data_store = {
    'tables': set(),
    'partitions': {},
    'query_results': [],
}


# ==================== 核心连接管理 ====================

@contextmanager
def get_hive_connection():
    # Hive 连接上下文管理器
    if data_alive:
        class MockCursor:
            def execute(self, *args, **kwargs): pass
            def fetchall(self): return []
            def fetchmany(self, size): return []
            @property
            def description(self): return []
            @property
            def rowcount(self): return 0
            def close(self): pass
        yield MockCursor()
        return

  
   
    conn = None
    cursor = None
    try:
        conn = hive.Connection(
            host=settings.HIVE_HOST,
            port=settings.HIVE_PORT,
            username=settings.HIVE_USER,
            database=settings.HIVE_DATABASE,
            auth=settings.HIVE_AUTH,  # 'NONE', 'LDAP', 'KERBEROS', 'NOSASL'
            password=getattr(settings, 'HIVE_PASSWORD', None)
        )
        cursor = conn.cursor()
        yield cursor
    except Exception as e:
        logger.error(f"Hive 连接异常: {str(e)}")
        raise
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


# ==================== 基础查询函数 ====================

def hive_query(sql: str, params: Optional[tuple] = None, limit: Optional[int] = None) -> List[Dict]:
    # 执行 Hive 查询并字典列表
    if data_alive:
        logger.info(f"[MOCK] hive_query: {sql}")
        return []


    
    if limit:
        sql = f"{sql} LIMIT {limit}"
    
    with get_hive_connection() as cursor:
        cursor.execute(sql, params or ())
        columns = [desc[0] for desc in cursor.description] if cursor.description else []
        return [dict(zip(columns, row)) for row in cursor.fetchall()]


def hive_execute(sql: str, params: Optional[tuple] = None) -> int:
   
    # 执行 Hive DDL/DML 语句
    if data_alive:
        logger.info(f"[MOCK] hive_execute: {sql}")
        return 0

   
    with get_hive_connection() as cursor:
        cursor.execute(sql, params or ())
        return cursor.rowcount


# ==================== 批量操作函数 ====================

def hive_batch_insert(table: str, data: List[Dict], partition: Optional[Dict] = None) -> int:
     # 批量插入数据到 Hive 表（自动处理分区）
    if data_alive:
        logger.info(f"[MOCK] hive_batch_insert: table={table}, records={len(data)}")
        _mock_data_store['tables'].add(table)
        return len(data)


    
    if not data:
        return 0
    
    columns = list(data[0].keys())
    col_str = ", ".join(columns)
    
    # 构建分区子句
    partition_clause = ""
    if partition:
        parts = ", ".join([f"{k}='{v}'" for k, v in partition.items()])
        partition_clause = f" PARTITION ({parts})"
    
    # 构建 VALUES
    values_list = []
    for row in data:
        vals = ", ".join([f"'{str(row.get(c, '')).replace("'", "''")}'" if isinstance(row.get(c), str) else str(row.get(c, 'NULL')) for c in columns])
        values_list.append(f"({vals})")
    
    sql = f"INSERT INTO TABLE {table}{partition_clause} VALUES {', '.join(values_list)}"
    
    with get_hive_connection() as cursor:
        cursor.execute(sql)
        return len(data)


def hive_load_from_django_model(django_model, hive_table: str,
                                 where: Optional[str] = None,
                                 transform: Optional[callable] = None) -> int:
    # 从 Django 模型加载数据到 Hive 表（支持条件过滤和数据转换）
    if data_alive:
        logger.info(f"[MOCK] hive_load_from_django_model: {hive_table}")
        _mock_data_store['tables'].add(hive_table)
        return 0


    queryset = django_model.objects.all()
    if where:
        queryset = queryset.extra(where=[where])
    
    data = []
    for obj in queryset.iterator(chunk_size=1000):
        row = {f.name: getattr(obj, f.name) for f in django_model._meta.fields}
        if transform:
            row = transform(row)
        data.append(row)
    
    if data:
        return hive_batch_insert(hive_table, data)
    return 0


# ==================== 分区管理函数 ====================

def hive_create_partition(table: str, partition_spec: Dict[str, str],
                          if_not_exists: bool = True) -> bool:
    #  True 表示成功
    if data_alive:
        logger.info(f"[MOCK] hive_create_partition: table={table}, spec={partition_spec}")
        _mock_data_store['partitions'][table] = partition_spec
        return True

    # 创建 Hive 分区
    

    parts = ", ".join([f"{k}='{v}'" for k, v in partition_spec.items()])
    exists_clause = "IF NOT EXISTS" if if_not_exists else ""
    sql = f"ALTER TABLE {table} ADD {exists_clause} PARTITION ({parts})"
    
    try:
        hive_execute(sql)
        return True
    except Exception as e:
        if "Duplicate" in str(e) or "already exists" in str(e):
            return True  # 分区已存在视为成功
        raise


def hive_drop_partition(table: str, partition_spec: Dict[str, str]) -> bool:
    #  True 表示成功
    if data_alive:
        logger.info(f"[MOCK] hive_drop_partition: table={table}, spec={partition_spec}")
        return True

    # 删除 Hive 分区（谨慎使用！）

    parts = ", ".join([f"{k}='{v}'" for k, v in partition_spec.items()])
    sql = f"ALTER TABLE {table} DROP IF EXISTS PARTITION ({parts})"
    hive_execute(sql)
    return True


def hive_get_partitions(table: str) -> List[Dict]:
    # 获取表的所有分区信息
    if data_alive:
        logger.info(f"[MOCK] hive_get_partitions: {table}")
        return _mock_data_store.get('partitions', {}).get(table, [])

    sql = f"SHOW PARTITIONS {table}"
    results = hive_query(sql)
    partitions = []
    for row in results:
        part_str = row.get('partition', '')
        # 解析 partition 字符串如: year=2024/month=01/day=15
        part_dict = {}
        for pair in part_str.split('/'):
            if '=' in pair:
                k, v = pair.split('=', 1)
                part_dict[k] = v
        partitions.append(part_dict)
    return partitions


# ==================== 元数据管理函数 ====================

def hive_list_tables(database: Optional[str] = None,
                     pattern: Optional[str] = None) -> List[str]:
    # 列出 Hive 表，支持通配符过滤
    if data_alive:
        logger.info(f"[MOCK] hive_list_tables: database={database}, pattern={pattern}")
        return list(_mock_data_store.get('tables', set()))

   
    

    db_clause = f" IN {database}" if database else ""
    sql = f"SHOW TABLES{db_clause}"
    
    if pattern:
        sql += f" '{pattern}'"
    
    results = hive_query(sql)
    return [list(row.values())[0] for row in results]


def hive_describe_table(table: str, extended: bool = False) -> Dict:
    # 的表结构
    if data_alive:
        logger.info(f"[MOCK] hive_describe_table: {table}")
        return {
            "columns": [{"name": "id", "type": "string", "comment": ""}],
            "partitions": [],
            "table_info": {"tableName": table} if extended else None
        }

    # 获取表结构信息
    

    sql = f"DESCRIBE {'EXTENDED' if extended else 'FORMATTED'} {table}"
    results = hive_query(sql)
    
    columns = []
    partitions = []
    table_info = {}
    
    current_section = "columns"
    for row in results:
        col_name = row.get('col_name', '').strip()
        data_type = row.get('data_type', '').strip()
        comment = row.get('comment', '').strip()
        
        if col_name == '# Partition Information':
            current_section = "partitions"
            continue
        if col_name == '# Detailed Table Information':
            current_section = "info"
            continue
            
        if current_section == "columns" and col_name and not col_name.startswith('#'):
            columns.append({"name": col_name, "type": data_type, "comment": comment})
        elif current_section == "partitions" and col_name:
            partitions.append({"name": col_name, "type": data_type})
        elif current_section == "info" and ':' in col_name:
            key = col_name.rstrip(':')
            table_info[key] = data_type
    
    return {
        "columns": columns,
        "partitions": partitions,
        "table_info": table_info if extended else None
    }


def hive_table_exists(table: str) -> bool:
    # 检查是否在数据存储中
    if data_alive:
        logger.info(f"[MOCK] hive_table_exists: {table}")
        return table in _mock_data_store.get('tables', set())

    # 检查表是否存在
   
    try:
        hive_execute(f"DESCRIBE {table}")
        return True
    except Exception:
        return False


# ==================== 数据同步函数 ====================

def hive_sync_from_sqlite(sqlite_table: str, hive_table: str,
                          sqlite_db_path: Optional[str] = None,
                          incremental_column: Optional[str] = None,
                          last_value: Optional[Any] = None) -> int:
    if data_alive:
        logger.info(f"[MOCK] hive_sync_from_sqlite: {sqlite_table} -> {hive_table}")
        _mock_data_store['tables'].add(hive_table)
        return 0

    # 从 SQLite 表同步数据到 Hive（支持增量同步）
    

   
    import sqlite3
    
    db_path = sqlite_db_path or settings.DATABASES['default']['NAME']
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    # 获取列信息
    cursor.execute(f"PRAGMA table_info({sqlite_table})")
    columns = [row['name'] for row in cursor.fetchall()]
    
    # 构建查询
    sql = f"SELECT * FROM {sqlite_table}"
    if incremental_column and last_value is not None:
        sql += f" WHERE {incremental_column} > {last_value}"
    sql += " ORDER BY " + (incremental_column or columns[0])
    
    cursor.execute(sql)
    
    # 批量插入 Hive
    batch_size = 500
    total = 0
    batch = []
    
    for row in cursor.fetchall():
        batch.append(dict(row))
        if len(batch) >= batch_size:
            hive_batch_insert(hive_table, batch)
            total += len(batch)
            batch = []
    
    if batch:
        hive_batch_insert(hive_table, batch)
        total += len(batch)
    
    conn.close()
    return total


# ==================== 流式查询函数 ====================

def hive_stream_query(sql: str, params: Optional[tuple] = None,
                      chunk_size: int = 1000) -> Generator[Dict, None, None]:
    if data_alive:
        logger.info(f"[MOCK] hive_stream_query: {sql}")
        return
        yield  # 使函数成为生成器

    # 流式查询大数据集（避免内存溢出）
    
   
    with get_hive_connection() as cursor:
        cursor.execute(sql, params or ())
        columns = [desc[0] for desc in cursor.description] if cursor.description else []
        
        while True:
            rows = cursor.fetchmany(chunk_size)
            if not rows:
                break
            for row in rows:
                yield dict(zip(columns, row))


# ==================== 实用工具函数 ====================

def hive_analyze_table(table: str, partition_spec: Optional[Dict] = None,
                       noscan: bool = False) -> None:
    if data_alive:
        logger.info(f"[MOCK] hive_analyze_table: {table}")
        return

    # 收集表统计信息（优化查询性能）
   
    partition_clause = ""
    if partition_spec:
        parts = ", ".join([f"{k}='{v}'" for k, v in partition_spec.items()])
        partition_clause = f" PARTITION ({parts})"
    
    noscan_clause = " NOSCAN" if noscan else ""
    sql = f"ANALYZE TABLE {table}{partition_clause} COMPUTE STATISTICS{noscan_clause}"
    hive_execute(sql)


def hive_set_variable(name: str, value: str) -> None:

    if data_alive:
        logger.info(f"[MOCK] hive_set_variable: {name}={value}")
        return

    # 设置 Hive 会话变量
   
    hive_execute(f"SET {name}={value}")


def hive_switch_database(database: str) -> None:
    if data_alive:
        logger.info(f"[MOCK] hive_switch_database: {database}")
        return

    # 切换数据库
   
    hive_execute(f"USE {database}")


def hive_show_databases(pattern: Optional[str] = None) -> List[str]:
    if data_alive:
        logger.info(f"[MOCK] hive_show_databases: pattern={pattern}")
        return ["default", "qqmusic"]

    # 列出所有数据库
   
    sql = "SHOW DATABASES"
    if pattern:
        sql += f" LIKE '{pattern}'"
    results = hive_query(sql)
    return [list(row.values())[0] for row in results]


def hive_create_table_as_select(target_table: str, source_sql: str,
                                 partition_by: Optional[str] = None,
                                 stored_as: str = "ORC") -> bool:
    #  True 表示成功
    if data_alive:
        logger.info(f"[MOCK] hive_create_table_as_select: {target_table}")
        _mock_data_store['tables'].add(target_table)
        return True

    # CTAS 创建表并插入数据（常用于数据仓库 ETL）
    
   
    sql = f"CREATE TABLE {target_table}"
    if partition_by:
        sql += f" PARTITIONED BY ({partition_by})"
    sql += f" STORED AS {stored_as} AS {source_sql}"
    
    hive_execute(sql)
    return True
