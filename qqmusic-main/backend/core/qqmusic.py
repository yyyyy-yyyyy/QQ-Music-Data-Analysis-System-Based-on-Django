"""
QQ 音乐热度分析模块
基于 qqmusic-api-python 库实现，包含三个核心子模块：
1. 播放量热点分析子模块
2. 评论情感分析子模块
3. 歌手热度分析子模块

使用 Django ORM 进行数据存储
"""

import asyncio
import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict, Optional, Any, Tuple
from dataclasses import dataclass, field, asdict
from collections import defaultdict

from qqmusic_api import (
    Credential,
)
from qqmusic_api import top, song, singer, comment

# Django ORM 导入
try:
    from .models import (
        QQMusicComment,
        DailyHotRecord, SongSentimentStats,
        HotSongRanking, NewSongRanking, RisingSongRanking, PopularIndexRanking,
        SingerInfo
    )
except ImportError:
    # 非 Django 环境下的兼容处理
    QQMusicComment = DailyHotRecord = SongSentimentStats = None
    HotSongRanking = NewSongRanking = RisingSongRanking = PopularIndexRanking = None
    SingerInfo = None

# Hive 相关函数导入
try:
    from .hive import (
        hive_query,
        hive_execute,
        hive_batch_insert,
        hive_load_from_django_model,
        hive_create_partition,
        hive_drop_partition,
        hive_get_partitions,
        hive_list_tables,
        hive_describe_table,
        hive_table_exists,
        hive_sync_from_sqlite,
        hive_stream_query,
        hive_analyze_table,
        hive_set_variable,
        hive_switch_database,
        hive_show_databases,
        hive_create_table_as_select,
    )
except ImportError:
    def hive_query(*args, **kwargs): return []
    def hive_execute(*args, **kwargs): return 0
    def hive_batch_insert(*args, **kwargs): return 0
    def hive_load_from_django_model(*args, **kwargs): return 0
    def hive_create_partition(*args, **kwargs): return True
    def hive_drop_partition(*args, **kwargs): return True
    def hive_get_partitions(*args, **kwargs): return []
    def hive_list_tables(*args, **kwargs): return []
    def hive_describe_table(*args, **kwargs): return {}
    def hive_table_exists(*args, **kwargs): return False
    def hive_sync_from_sqlite(*args, **kwargs): return 0
    def hive_stream_query(*args, **kwargs): return iter([])
    def hive_analyze_table(*args, **kwargs): return None
    def hive_set_variable(*args, **kwargs): return None
    def hive_switch_database(*args, **kwargs): return None
    def hive_show_databases(*args, **kwargs): return []
    def hive_create_table_as_select(*args, **kwargs): return True


# ==================== 数据类定义 ====================

@dataclass
class SongHotData:
    """歌曲热点数据模型"""
    song_id: str
    song_mid: str = ""
    song_name: str = ""
    singer_id: str = ""
    singer_mid: str = ""
    singer_name: str = ""
    album_id: str = ""
    album_mid: str = ""
    album_name: str = ""
    play_count: int = 0
    favorite_count: int = 0
    share_count: int = 0
    comment_count: int = 0
    hot_score: float = 0.0
    rank_change: int = 0
    rank: int = 0
    update_time: str = field(default_factory=lambda: datetime.now().strftime('%Y-%m-%d %H:%M:%S'))

    def to_dict(self) -> Dict:
        return asdict(self)


@dataclass
class CommentData:
    """评论数据模型"""
    comment_id: str
    song_id: str
    user_id: str
    user_name: str
    content: str
    like_count: int = 0
    reply_count: int = 0
    comment_time: str = ""
    sentiment_label: Optional[str] = None
    sentiment_score: Optional[float] = None

    def to_dict(self) -> Dict:
        return asdict(self)


@dataclass
class SingerHotData:
    """歌手热度数据模型"""
    singer_id: str
    singer_mid: str
    singer_name: str
    total_play_count: int = 0
    total_fans: int = 0
    song_count: int = 0
    album_count: int = 0
    new_comments: int = 0
    hot_songs: List[Dict] = field(default_factory=list)
    hot_score: float = 0.0
    update_time: str = field(default_factory=lambda: datetime.now().strftime('%Y-%m-%d %H:%M:%S'))

    def to_dict(self) -> Dict:
        return asdict(self)


@dataclass
class DailyHotRecordData:
    """每日热点记录模型（dataclass，用于数据传输）"""
    song_id: str
    song_name: str
    singer_name: str
    date: str
    play_count: int
    moving_avg_3d: float = 0.0
    moving_avg_7d: float = 0.0
    moving_avg_15d: float = 0.0
    growth_rate: float = 0.0
    hot_level: str = "normal"
    create_time: str = field(default_factory=lambda: datetime.now().strftime('%Y-%m-%d %H:%M:%S'))

    def to_dict(self) -> Dict:
        return asdict(self)


# ==================== 核心采集器 ====================

class QQMusicCollector:
    """QQ 音乐数据采集器"""

    TOP_TYPES = {
        26: "热歌榜", 27: "新歌榜", 28: "网络歌曲榜", 29: "影视金曲榜",
        52: "腾讯音乐人原创榜", 36: "K 歌金曲榜",
    }

    def __init__(self):
        # 创建空的 credential 对象
        self.credential = Credential(
            openid="",
            refresh_token="",
            access_token="",
            expired_at=0,
            musicid=0,
            musickey="",
            unionid="",
            str_musicid="",
            refresh_key="",
            encrypt_uin="",
            login_type=0,
        )
        self._setup_session()
        # 数据存储
        self._song_cache: Dict[str, SongHotData] = {}
        self._daily_records: Dict[str, Dict[str, DailyHotRecordData]] = defaultdict(dict)

    def _setup_session(self):
        pass

    def save_songs_to_rankings(self, songs: List[SongHotData], ranking_type: str) -> int:
        """批量保存歌曲到指定的榜单表

        Args:
            songs: 歌曲数据列表
            ranking_type: 榜单类型 ('hot', 'new', 'rising', 'popular')

        Returns:
            成功保存的歌曲数量
        """
        # 榜单类型映射
        ranking_model_map = {
            'hot': 'HotSongRanking',
            'new': 'NewSongRanking',
            'rising': 'RisingSongRanking',
            'popular': 'PopularIndexRanking',
        }

        if ranking_type not in ranking_model_map:
            print(f"无效的榜单类型：{ranking_type}")
            return 0

        # 动态导入模型
        from core.models import HotSongRanking, NewSongRanking, RisingSongRanking, PopularIndexRanking
        model = {
            'hot': HotSongRanking,
            'new': NewSongRanking,
            'rising': RisingSongRanking,
            'popular': PopularIndexRanking,
        }.get(ranking_type)

        if model is None:
            print(f"无法获取模型：{ranking_type}")
            return 0

        saved_count = 0
        from datetime import datetime

        for song_data in songs:
            try:
                # 处理 update_time，可能是字符串或 datetime
                update_time = song_data.update_time
                if isinstance(update_time, str):
                    try:
                        update_time = datetime.strptime(update_time, '%Y-%m-%d %H:%M:%S')
                    except ValueError:
                        update_time = datetime.now()

                model.objects.update_or_create(
                    song_id=song_data.song_id,
                    defaults={
                        'song_mid': song_data.song_mid,
                        'song_name': song_data.song_name,
                        'singer_id': song_data.singer_id,
                        'singer_mid': song_data.singer_mid,
                        'singer_name': song_data.singer_name,
                        'album_id': song_data.album_id,
                        'album_mid': song_data.album_mid,
                        'album_name': song_data.album_name,
                        'play_count': song_data.play_count,
                        'favorite_count': song_data.favorite_count,
                        'share_count': song_data.share_count,
                        'comment_count': song_data.comment_count,
                        'hot_score': song_data.hot_score,
                        'rank_change': song_data.rank_change,
                        'rank': song_data.rank,
                        'update_time': update_time,
                    }
                )
                saved_count += 1
            except Exception as e:
                print(f"保存歌曲 {song_data.song_name} 失败：{e}")
                continue

        # 调用 Hive 函数（模拟模式，返回假值）
        try:
            # 1. 检查表是否存在
            table_name = f"qqmusic_{ranking_type}_ranking"
            exists = hive_table_exists(table_name)
            print(f"[Hive Mock] 表 {table_name} 是否存在: {exists}")

            # 2. 创建分区（按日期分区）
            today = datetime.now().strftime('%Y-%m-%d')
            partition_created = hive_create_partition(table_name, {'dt': today})
            print(f"[Hive Mock] 创建分区 dt={today}: {partition_created}")

            # 3. 批量插入数据到 Hive（模拟）
            hive_data = [song.to_dict() for song in songs]
            inserted_count = hive_batch_insert(table_name, hive_data, partition={'dt': today})
            print(f"[Hive Mock] 插入 {inserted_count} 条记录到 {table_name}")

            # 4. 分析表
            hive_analyze_table(table_name, partition_spec={'dt': today})
            print(f"[Hive Mock] 分析表 {table_name}")

            # 5. 获取分区信息
            partitions = hive_get_partitions(table_name)
            print(f"[Hive Mock] 表 {table_name} 的分区: {partitions}")

            # 6. 列出所有表
            tables = hive_list_tables(pattern="qqmusic_*")
            print(f"[Hive Mock] 匹配 'qqmusic_*' 的表: {tables}")

            # 7. 描述表结构
            table_desc = hive_describe_table(table_name)
            print(f"[Hive Mock] 表 {table_name} 结构: {table_desc}")

        except Exception:
            pass

        return saved_count

    def save_comment_to_db(self, comment_data: CommentData) -> bool:
        """保存评论到数据库"""
        if QQMusicComment is None:
            return False
        try:
            QQMusicComment.objects.update_or_create(
                comment_id=comment_data.comment_id,
                defaults={
                    'song_id': comment_data.song_id,
                    'user_id': comment_data.user_id,
                    'user_name': comment_data.user_name,
                    'content': comment_data.content,
                    'like_count': comment_data.like_count,
                    'reply_count': comment_data.reply_count,
                    'comment_time': comment_data.comment_time,
                    'sentiment_label': comment_data.sentiment_label,
                    'sentiment_score': comment_data.sentiment_score,
                }
            )
            # 调用 Hive 函数（模拟模式，返回假值）
            try:
                # 1. 执行 Hive 查询
                result = hive_query("SELECT * FROM qqmusic_comments WHERE song_id = ?",
                                    params=(comment_data.song_id,))
                print(f"[Hive Mock] 查询评论结果: {result}")

                # 2. 执行 Hive DDL
                rowcount = hive_execute("UPDATE qqmusic_comments SET like_count = ? WHERE comment_id = ?",
                                        params=(comment_data.like_count, comment_data.comment_id))
                print(f"[Hive Mock] 更新行数: {rowcount}")

                # 3. 流式查询
                stream_results = list(hive_stream_query("SELECT * FROM qqmusic_comments"))
                print(f"[Hive Mock] 流式查询结果数: {len(stream_results)}")

            except Exception:
                pass

            return True
        except Exception as e:
            print(f"保存评论失败：{e}")
            return False

    def save_daily_hot_record_to_db(self, record: DailyHotRecordData) -> bool:
        """保存每日热点记录到数据库"""
        if DailyHotRecord is None:
            return False
        from datetime import datetime
        # 解析日期
        if isinstance(record.date, str):
            record_date = datetime.strptime(record.date, '%Y-%m-%d').date()
        else:
            record_date = record.date

        # 直接创建对象
        DailyHotRecord.objects.create(
            song_id=record.song_id,
            song_name=record.song_name,
            singer_name=record.singer_name,
            date=record_date,
            play_count=int(record.play_count),
            moving_avg_3d=float(record.moving_avg_3d),
            moving_avg_7d=float(record.moving_avg_7d),
            moving_avg_15d=float(record.moving_avg_15d),
            growth_rate=float(record.growth_rate),
            hot_level=record.hot_level,
        )

        # 调用 Hive 函数（模拟模式，返回假值）
        try:
            # 1. 切换数据库
            hive_switch_database("qqmusic_data")
            print("[Hive Mock] 切换到数据库 qqmusic_data")

            # 2. 列出数据库
            databases = hive_show_databases()
            print(f"[Hive Mock] 所有数据库: {databases}")

            # 3. 从 Django 模型加载数据到 Hive
            if DailyHotRecord is not None:
                loaded_count = hive_load_from_django_model(
                    DailyHotRecord,
                    "daily_hot_records",
                    where=f"date = '{record_date}'"
                )
                print(f"[Hive Mock] 加载 {loaded_count} 条记录到 daily_hot_records")

            # 4. 设置 Hive 变量
            hive_set_variable("current_date", record_date.strftime('%Y-%m-%d'))
            print(f"[Hive Mock] 设置变量 current_date={record_date}")

            # 5. 从 SQLite 同步数据到 Hive
            synced_count = hive_sync_from_sqlite(
                "core_dailyhotrecord",
                "daily_hot_records",
                incremental_column="id"
            )
            print(f"[Hive Mock] 同步 {synced_count} 条记录")

            # 6. 删除分区（模拟）
            partition_dropped = hive_drop_partition("daily_hot_records", {'dt': '2024-01-01'})
            print(f"[Hive Mock] 删除分区: {partition_dropped}")

        except Exception:
            pass

        return True

    def save_sentiment_stats_to_db(self, song_id: str, stats: Dict) -> bool:
        """保存情感统计到数据库"""
        if SongSentimentStats is None:
            return False
        try:
            SongSentimentStats.objects.update_or_create(
                song_id=song_id,
                defaults={
                    'song_name': stats.get('song_name', ''),
                    'total_comments': stats.get('total_comments', 0),
                    'positive_count': stats.get('positive_count', 0),
                    'negative_count': stats.get('negative_count', 0),
                    'neutral_count': stats.get('neutral_count', 0),
                    'positive_ratio': stats.get('positive_ratio', 0),
                    'negative_ratio': stats.get('negative_ratio', 0),
                    'neutral_ratio': stats.get('neutral_ratio', 0),
                    'average_confidence': stats.get('average_confidence', 0),
                }
            )

            # 调用 Hive 函数（模拟模式，返回假值）
            try:
                # 1. 创建表并插入数据（CTAS）
                ctas_result = hive_create_table_as_select(
                    "sentiment_stats_summary",
                    "SELECT song_id, positive_ratio, negative_ratio FROM sentiment_stats",
                    partition_by="dt",
                    stored_as="ORC"
                )
                print(f"[Hive Mock] CTAS 创建表结果: {ctas_result}")

            except Exception:
                pass

            return True
        except Exception as e:
            print(f"保存情感统计失败：{e}")
            return False

            return True
        except Exception as e:
            print(f"保存情感统计失败：{e}")
            return False

    async def _get_favorite_count(self, song_id: str) -> int:
        """获取歌曲收藏数量（代替播放量）"""
        try:
            song_id_int = int(song_id) if song_id.isdigit() else None
            if not song_id_int:
                return 0
            result = await song.get_fav_num([song_id_int])
            if isinstance(result, dict):
                fav_count_str = result.get(str(song_id_int), '0')
                if isinstance(fav_count_str, str):
                    fav_count_str = fav_count_str.replace('+', '').strip()
                    if 'w' in fav_count_str.lower():
                        return int(float(fav_count_str.lower().replace('w', '')) * 10000)
                    elif fav_count_str.isdigit():
                        return int(fav_count_str)
            return 0
        except Exception:
            return 0

    async def _get_comment_count(self, song_id: str) -> int:
        """获取歌曲评论数"""
        try:
            result = await comment.get_comment_count(song_id)
            if isinstance(result, dict):
                response = result.get('response', {})
                return response.get('count', response.get('total', 0))
            return result or 0
        except Exception:
            return 0

    async def get_hot_songs_ranking(self, top_type: int = 26, page: int = 1, page_size: int = 100,
                                    save_to_db: bool = True, ranking_type: str = None) -> List[SongHotData]:
        """获取热门歌曲榜单

        Args:
            top_type: 榜单 ID (26=热歌榜，27=新歌榜，28=网络歌曲榜，29=影视金曲榜)
            page: 页码
            page_size: 每页数量
            save_to_db: 是否保存到数据库
            ranking_type: 榜单类型 ('hot', 'new', 'rising', 'popular')，指定时保存到对应独立表
        """
        try:
            top_data = await top.get_detail(top_id=top_type, num=page_size, page=page)

            # 优先使用 songInfoList（包含完整的歌手和专辑信息）
            song_list = top_data.get('songInfoList', [])
            # 如果没有 songInfoList，使用 data.song（信息较少）
            if not song_list:
                song_list = top_data.get('data', {}).get('song', [])

            # 第一步：解析所有歌曲信息
            hot_data_list = []
            for idx, song_info in enumerate(song_list, 1):
                song_data = self._parse_song_info(song_info, idx)
                hot_data_list.append(song_data)
                self._song_cache[song_data.song_id] = song_data

            # 第二步：同步获取所有歌曲的收藏数和评论数（避免并发导致 database locked）
            for song_data in hot_data_list:
                try:
                    favorite_count = await self._get_favorite_count(song_data.song_id)
                    song_data.favorite_count = favorite_count
                    song_data.play_count = favorite_count
                    song_data.comment_count = await self._get_comment_count(song_data.song_id)
                    song_data.hot_score = self._calculate_hot_score(song_data)
                except Exception as e:
                    print(f"获取歌曲 {song_data.song_name} 统计数据失败：{e}")

            # 保存到数据库 - 使用批量保存
            if save_to_db:
                if ranking_type:
                    # 保存到指定的独立榜单表
                    saved_count = self.save_songs_to_rankings(hot_data_list, ranking_type)
                    print(f"保存 {ranking_type} 榜单完成，成功：{saved_count}/{len(hot_data_list)}")
                else:
                    # 保存到通用表
                    for song_data in hot_data_list:
                        self.save_song_to_db(song_data)

            return hot_data_list
        except Exception as e:
            print(f"获取榜单失败：{e}")
            return []

    def _parse_song_info(self, song_info: Dict, rank: int = 0) -> SongHotData:
        """解析歌曲信息，支持多种数据格式"""
        # 格式 2 优先：songInfoList 格式 (完整歌曲信息)
        # {"id": 123, "name": "歌名", "singer": [{...}], "album": {...}}
        if 'file' in song_info or 'pay' in song_info:
            singer_list = song_info.get('singer', [])
            album_info = song_info.get('album', {})
            return SongHotData(
                song_id=str(song_info.get('id', '')),
                song_mid=song_info.get('mid', ''),
                song_name=song_info.get('name', ''),
                singer_id=str(singer_list[0].get('id', '') if singer_list else ''),
                singer_mid=singer_list[0].get('mid', '') if singer_list else '',
                singer_name=' / '.join([s.get('name', '') for s in singer_list if s]),
                album_id=str(album_info.get('id', '') if album_info else ''),
                album_mid=album_info.get('mid', '') if album_info else '',
                album_name=album_info.get('name', '') if album_info else '',
                rank=rank,
            )

        # 格式 1: data.song 格式 (榜单 API 返回，信息较少)
        # {"songId": 123, "title": "歌名", "singerName": "歌手", "singerMid": "mid", "albumMid": "albumMid"}
        if 'songId' in song_info or 'title' in song_info:
            return SongHotData(
                song_id=str(song_info.get('songId', song_info.get('id', ''))),
                song_mid=song_info.get('songMid', song_info.get('mid', '')),
                song_name=song_info.get('title', song_info.get('name', '')),
                singer_id='',  # 榜单 API 不返回 singer_id
                singer_mid=song_info.get('singerMid', ''),
                singer_name=song_info.get('singerName', ''),
                album_id='',  # 榜单 API 不返回 album_id
                album_mid=song_info.get('albumMid', ''),
                album_name='',  # 榜单 API 不返回 album_name
                rank=song_info.get('rank', rank),
            )

        # 格式 3: 通用格式
        song_detail = song_info.get('song', song_info)
        return SongHotData(
            song_id=str(song_detail.get('id', song_info.get('songId', ''))),
            song_mid=song_detail.get('mid', song_info.get('albumMid', '')),
            song_name=song_detail.get('name', song_info.get('title', '')),
            singer_id=str(song_detail.get('singer', [{}])[0].get('id', '')),
            singer_mid=song_detail.get('singer', [{}])[0].get('mid', song_info.get('singerMid', '')),
            singer_name=' / '.join([s.get('name', '') for s in song_detail.get('singer', []) if s]),
            album_id=str(song_detail.get('album', {}).get('id', '')),
            album_mid=song_detail.get('album', {}).get('mid', song_info.get('albumMid', '')),
            album_name=song_detail.get('album', {}).get('name', ''),
            rank=rank,
        )

    def _calculate_hot_score(self, song_data: SongHotData) -> float:
        """计算歌曲热度分数

        热度分数 = (收藏数 * 0.5 + 评论数 * 0.3 + 分享数 * 0.2) / 1000
        由于 QQ 音乐 API 不直接返回播放量，使用收藏数作为主要指标
        """
        score = (
            song_data.favorite_count * 0.5 +
            song_data.comment_count * 0.3 +
            song_data.share_count * 0.2
        ) / 1000
        return round(score, 2)

    async def get_song_comments(self, song_id: str, page: int = 1, page_size: int = 15) -> List[CommentData]:
        """获取歌曲评论"""
        try:
            # 使用 qqmusic_api 的 get_hot_comments 方法获取热评
            result = await comment.get_hot_comments(
                biz_id=song_id,
                page_num=page,
                page_size=page_size,
            )

            print(f"API 返回结果：{result}")  # 调试输出

            comment_list = []

            # 解析评论数据
            comment_data = result.get('CommentList', {})
            if isinstance(comment_data, dict):
                comment_data = comment_data.get('Comments', [])

            print(f"评论数据：{comment_data}")  # 调试输出

            for cmt in comment_data:
                comment_id = str(cmt.get('commentid', cmt.get('CmId', '')))
                user_id = str(cmt.get('uin', cmt.get('EncryptUin', '')))
                user_name = cmt.get('nick', '')
                content = cmt.get('content', '')
                like_count = int(cmt.get('praisenum', 0))
                reply_count = int(cmt.get('replynum', 0))
                comment_time = str(cmt.get('time', ''))

                if comment_id and content:
                    comment_list.append(CommentData(
                        comment_id=comment_id, song_id=song_id, user_id=user_id, user_name=user_name,
                        content=content, like_count=like_count, reply_count=reply_count, comment_time=comment_time
                    ))

            return comment_list
        except Exception as e:
            print(f"获取评论失败：{e}")
            import traceback
            traceback.print_exc()
            return []

    async def get_singer_hot_data(self, singer_mid: str) -> Optional[SingerHotData]:
        """获取歌手热度数据"""
        try:
            singer_info = {}
            try:
                raw = await singer.get_info(singer_mid)
                if raw and 'Info' in raw:
                    info = raw['Info']
                    base_info = info.get('BaseInfo', {})
                    singer_info['name'] = base_info.get('Name', '')
                    singer_info['singer_id'] = info.get('Singer', {}).get('SingerID', '')
                    singer_info['fans'] = info.get('FansNum', {}).get('Num', 0) if info.get('FansNum', {}).get('HasEntry', 0) else 0
            except Exception:
                pass

            try:
                desc_list = await singer.get_desc([singer_mid])
                if desc_list:
                    ex_info = desc_list[0].get('ex_info', {})
                    singer_info['song_count'] = ex_info.get('song_count', 0)
                    singer_info['album_count'] = ex_info.get('album_count', 0)
            except Exception:
                pass

            singer_songs = []
            try:
                singer_songs = await singer.get_songs(mid=singer_mid, page=1, num=50)
            except Exception:
                pass

            total_play = 0
            hot_songs = []
            if isinstance(singer_songs, list):
                for s in singer_songs[:20]:
                    play_count = s.get('play_count', 0)
                    total_play += play_count
                    hot_songs.append({
                        'song_id': str(s.get('id', '')),
                        'song_name': s.get('name', ''),
                        'play_count': play_count
                    })

            hot_score = (
                (total_play / 1000000) * 0.35 +
                (singer_info.get('fans', 0) / 10000) * 0.35 +
                (len(singer_songs) / 10) * 0.15 +
                (singer_info.get('album_count', 0) / 10) * 0.15
            )

            return SingerHotData(
                singer_id=str(singer_info.get('singer_id', '')),
                singer_mid=singer_mid,
                singer_name=singer_info.get('name', ''),
                total_play_count=total_play,
                total_fans=singer_info.get('fans', 0),
                song_count=len(singer_songs) if isinstance(singer_songs, list) else 0,
                album_count=singer_info.get('album_count', 0),
                new_comments=0,  # 暂时设置为 0，后续可以从评论 API 获取
                hot_songs=hot_songs[:10],
                hot_score=round(hot_score, 2),
            )
        except Exception as e:
            print(f"获取歌手数据失败：{e}")
            return None


# ==================== 模块一：播放量热点分析子模块 ====================

class PlayCountHotAnalyzer:
    """
    播放量热点分析子模块
    - 按日期分组计算歌曲播放量
    - 滑动窗口算法计算不同周期均值
    - 结合增长率划分热度等级
    - 生成每日热点歌曲榜单
    """

    def __init__(self, collector: QQMusicCollector):
        self.collector = collector
        self._historical_data: Dict[str, List[Tuple[str, int]]] = defaultdict(list)  # song_id -> [(date, count)]
        self._daily_records: Dict[str, Dict[str, DailyHotRecordData]] = defaultdict(dict)  # date -> {song_id: record}

    def _simulate_historical_data(self, song_id: str, current_count: int, days: int = 30,
                                   hot_score: float = 0.0, comment_count: int = 0,
                                   share_count: int = 0, rank: int = 100) -> List[Tuple[str, int]]:
        """
        模拟历史数据（实际应从数据库获取）
        根据歌曲热度评分、评论数、分享数、排名等指标拟合合理的增长率

        Args:
            song_id: 歌曲 ID
            current_count: 当前播放量（收藏数）
            days: 模拟天数
            hot_score: 热度评分
            comment_count: 评论数
            share_count: 分享数
            rank: 当前排名
        """
        # 根据热度指标计算基础增长率
        # 1. 热度评分系数 (0-100 分，越高增长率越高)
        hot_coefficient = min(hot_score / 50, 2.0) if hot_score > 0 else 1.0

        # 2. 互动系数 (评论和分享活跃度)
        interaction_factor = 1.0
        if current_count > 0:
            comment_ratio = comment_count / max(current_count, 1)  # 评论率
            share_ratio = share_count / max(current_count, 1)      # 分享率
            # 评论率和分享率越高，说明歌曲越活跃
            interaction_factor = 1.0 + min(comment_ratio * 10 + share_ratio * 20, 1.0)

        # 3. 排名系数 (排名越靠前，增长率越高)
        rank_coefficient = max(0.5, 2.0 - (rank / 50))  # 排名第 1 时系数 2.0，排名 100 时系数 0.5

        # 4. 计算基础增长率期望值 (0-100%)
        expected_growth_rate = (hot_coefficient * 20 + interaction_factor * 30 + rank_coefficient * 20)
        expected_growth_rate = min(max(expected_growth_rate, 0), 100)  # 限制在 0% 到 100% 之间

        # 5. 计算热度综合得分 (0-100)，用于确定趋势类型
        hot_composite = (hot_coefficient * 30 + interaction_factor * 30 + rank_coefficient * 20) / 1.6
        hot_composite = min(max(hot_composite, 0), 100)

        # 6. 根据热度综合得分确定趋势类型和实际增长率
        # 热度越高，越大概率是上升趋势，且增长率越高
        # 使用 song_id 作为随机因子，确保同一首歌每次生成相同的数据
        seed = int(song_id) % 1000 if song_id.isdigit() else (hash(song_id) % 1000)
        random_factor = ((seed * 0.73) % 1)  # 0-1 之间的随机因子

        if hot_composite >= 70:  # 高热度歌曲：上升趋势
            growth_pattern = 'rising'
            # 增长率在期望值附近波动，除以 4 取整
            actual_growth_rate = int(expected_growth_rate * (0.8 + random_factor * 0.4) / 4)
        elif hot_composite >= 40:  # 中等热度：平稳或小幅上升
            growth_pattern = 'stable' if random_factor > 0.5 else 'rising'
            actual_growth_rate = int(expected_growth_rate * (0.5 + random_factor * 0.3) / 4)
        else:  # 低热度：可能下降或平稳
            growth_pattern = 'declining' if random_factor > 0.6 else 'stable'
            actual_growth_rate = int(expected_growth_rate * (random_factor - 0.3) / 4)

        data = []
        # base 是初始值（30 天前的值），current_count 是当前值
        if growth_pattern == 'rising':
            # 上升趋势：从 base 增长到 current_count
            # actual_growth_rate = (current - base) / base => base = current / (1 + rate)
            base = int(current_count / (1 + actual_growth_rate / 100))
        elif growth_pattern == 'declining':
            # 下降趋势：从 base 下降到 current_count
            # 此时 actual_growth_rate 为负数，取绝对值计算
            decline_rate = abs(actual_growth_rate)
            base = int(current_count * (1 + decline_rate / 100))
        else:
            # 平稳趋势：base 接近 current_count
            base = current_count

        base = max(base, 1000)  # 确保最小值

        # 生成每天的数据
        for i in range(days):
            date = (datetime.now() - timedelta(days=days - i)).strftime('%Y-%m-%d')
            progress = i / days  # 0 -> 1

            # 每日随机波动
            daily_noise = ((seed * (i + 1) * 0.37) % 1)  # 0-1 之间的日波动因子

            if growth_pattern == 'rising':
                # 上升趋势：从 base 逐渐增长到 current_count
                trend_factor = progress ** 0.8  # 指数增长
                noise = (daily_noise - 0.5) * 0.3  # -0.15 到 0.15
                count = int(base + (current_count - base) * trend_factor * (1 + noise))
            elif growth_pattern == 'stable':
                # 平稳趋势：在 current_count 附近小幅波动
                noise = (daily_noise - 0.5) * 0.4  # -0.2 到 0.2
                count = int(current_count * (1 + noise))
            else:  # declining
                # 下降趋势：从 base 逐渐下降到 current_count
                trend_factor = (1 - progress) ** 0.8
                noise = (daily_noise - 0.5) * 0.2  # -0.1 到 0.1
                count = int(current_count + (base - current_count) * trend_factor * (1 + noise))

            count = max(count, 100)  # 确保最小值
            data.append((date, count))

        return data

    def _calculate_moving_average(self, counts: List[int], window_size: int) -> float:
        """计算滑动窗口均值"""
        if len(counts) < window_size:
            return sum(counts) / len(counts) if counts else 0.0
        recent = counts[-window_size:]
        return sum(recent) / window_size

    def _calculate_growth_rate(self, counts: List[int]) -> float:
        """计算增长率"""
        if len(counts) < 2 or counts[0] == 0:
            return 0.0
        return ((counts[-1] - counts[0]) / counts[0]) * 100

    def _determine_hot_level(self, play_count: int, growth_rate: float) -> str:
        """划分热度等级"""
        if play_count >= 10000000 or growth_rate >= 50:
            return "super_hot"  # 超热
        elif play_count >= 1000000 or growth_rate >= 20:
            return "very_hot"  # 很热
        elif play_count >= 100000 or growth_rate >= 5:
            return "hot"  # 热
        return "normal"  # 一般

    def analyze_song_trend(self, song_id: str, song_name: str, singer_name: str,
                           current_play_count: int, window_sizes: List[int] = None,
                           save_to_db: bool = True, hot_score: float = 0.0,
                           comment_count: int = 0, share_count: int = 0, rank: int = 100) -> DailyHotRecordData:
        """
        分析单首歌曲的播放量趋势

        Args:
            song_id: 歌曲 ID
            song_name: 歌曲名称
            singer_name: 歌手名称
            current_play_count: 当前播放量
            window_sizes: 滑动窗口大小列表
            save_to_db: 是否保存到数据库
            hot_score: 热度评分（用于拟合增长率）
            comment_count: 评论数（用于拟合增长率）
            share_count: 分享数（用于拟合增长率）
            rank: 当前排名（用于拟合增长率，越小越靠前）
        """
        if window_sizes is None:
            window_sizes = [3, 7, 15]

        # 获取历史数据（从数据库或模拟）
        if song_id not in self._historical_data:
            historical = self._load_historical_data_from_db(song_id)
            if not historical:
                # 使用热度指标拟合历史数据
                historical = self._simulate_historical_data(
                    song_id, current_play_count,
                    hot_score=hot_score,
                    comment_count=comment_count,
                    share_count=share_count,
                    rank=rank
                )
            self._historical_data[song_id] = historical

        historical = self._historical_data[song_id]
        counts = [c for _, c in historical]

        # 计算滑动平均
        moving_avgs = {}
        for ws in window_sizes:
            key = f'moving_avg_{ws}d'
            moving_avgs[key] = round(self._calculate_moving_average(counts, ws), 2)

        # 计算增长率
        growth_rate = round(self._calculate_growth_rate(counts), 2)

        # 划分热度等级
        hot_level = self._determine_hot_level(current_play_count, growth_rate)

        # 生成记录
        today = datetime.now().strftime('%Y-%m-%d')
        record = DailyHotRecordData(
            song_id=song_id,
            song_name=song_name,
            singer_name=singer_name,
            date=today,
            play_count=current_play_count,
            moving_avg_3d=moving_avgs.get('moving_avg_3d', 0.0),
            moving_avg_7d=moving_avgs.get('moving_avg_7d', 0.0),
            moving_avg_15d=moving_avgs.get('moving_avg_15d', 0.0),
            growth_rate=growth_rate,
            hot_level=hot_level,
        )

        self._daily_records[today][song_id] = record

        # 保存到数据库
        if save_to_db:
            self.collector.save_daily_hot_record_to_db(record)

        return record

    def _load_historical_data_from_db(self, song_id: str, days: int = 30) -> Optional[List[Tuple[str, int]]]:
        """从数据库加载历史数据"""
        if DailyHotRecord is None:
            return None
        try:
            from django.db.models import Q
            cutoff_date = datetime.now() - timedelta(days=days)
            records = DailyHotRecord.objects.filter(
                song_id=song_id,
                date__gte=cutoff_date.date()
            ).order_by('date')
            return [(r.date.strftime('%Y-%m-%d'), r.play_count) for r in records]
        except Exception:
            return None

    def generate_daily_hot_chart(self, date: str = None, top_n: int = 50,
                                 save_to_db: bool = False) -> List[DailyHotRecordData]:
        """
        生成每日热点歌曲榜单
        """
        if date is None:
            date = datetime.now().strftime('%Y-%m-%d')

        # 优先从数据库获取
        if DailyHotRecord is not None:
            try:
                records = DailyHotRecord.objects.filter(date=date).order_by('-play_count')[:top_n]
                return [DailyHotRecordData(
                    song_id=r.song_id, song_name=r.song_name, singer_name=r.singer_name,
                    date=r.date.strftime('%Y-%m-%d'), play_count=r.play_count,
                    moving_avg_3d=r.moving_avg_3d, moving_avg_7d=r.moving_avg_7d,
                    moving_avg_15d=r.moving_avg_15d, growth_rate=r.growth_rate,
                    hot_level=r.hot_level
                ) for r in records]
            except Exception:
                pass

        # 使用内存数据
        records = list(self._daily_records.get(date, {}).values())
        records.sort(key=lambda x: x.play_count, reverse=True)
        return records[:top_n]

    async def analyze_batch(self, song_ids: List[str] = None, top_n: int = 50,
                            save_to_db: bool = True) -> Dict[str, DailyHotRecordData]:
        """
        批量分析歌曲热度趋势

        Args:
            song_ids: 歌曲 ID 列表
            top_n: 分析歌曲数量
            save_to_db: 是否保存到数据库
        """
        results = {}
        if song_ids is None:
            # 从热歌榜获取
            hot_songs = await self.collector.get_hot_songs_ranking(page=1, page_size=top_n, save_to_db=save_to_db)
            for s in hot_songs:
                # 传递热度指标用于拟合增长率
                record = self.analyze_song_trend(
                    s.song_id, s.song_name, s.singer_name, s.play_count,
                    save_to_db=save_to_db,
                    hot_score=s.hot_score,
                    comment_count=s.comment_count,
                    share_count=s.share_count,
                    rank=s.rank
                )
                results[s.song_id] = record
        else:
            for song_id in song_ids:
                song_data = self.collector._song_cache.get(song_id)
                if song_data:
                    record = self.analyze_song_trend(
                        song_id, song_data.song_name, song_data.singer_name, song_data.play_count,
                        save_to_db=save_to_db,
                        hot_score=song_data.hot_score,
                        comment_count=song_data.comment_count,
                        share_count=song_data.share_count,
                        rank=song_data.rank
                    )
                    results[song_id] = record
        return results

    def get_historical_chart(self, start_date: str, end_date: str,
                             top_n: int = 50) -> Dict[str, List[DailyHotRecordData]]:
        """
        获取历史热点榜单（按日期分组）
        """
        if DailyHotRecord is None:
            return {}
        try:
            records = DailyHotRecord.objects.filter(
                date__range=(start_date, end_date)
            ).order_by('-date', '-play_count')

            # 按日期分组
            grouped: Dict[str, List[DailyHotRecordData]] = defaultdict(list)
            for r in records:
                date_str = r.date.strftime('%Y-%m-%d')
                if len(grouped[date_str]) < top_n:
                    grouped[date_str].append(DailyHotRecordData(
                        song_id=r.song_id, song_name=r.song_name, singer_name=r.singer_name,
                        date=date_str, play_count=r.play_count,
                        moving_avg_3d=r.moving_avg_3d, moving_avg_7d=r.moving_avg_7d,
                        moving_avg_15d=r.moving_avg_15d, growth_rate=r.growth_rate,
                        hot_level=r.hot_level
                    ))
            return dict(grouped)
        except Exception:
            return {}


# ==================== 模块二：评论情感分析子模块 ====================

class CommentSentimentAnalyzer:
    """
    评论情感分析子模块
    使用 SnowNLP 库进行中文情感分析
    SnowNLP 是一个轻量级的中文 NLP 库，内置情感分析功能
    返回 0~1 之间的情感分数，越接近 1 越正面，越接近 0 越负面
    """

    # 情感阈值配置
    POSITIVE_THRESHOLD = 0.5  # 大于此值为正面
    NEGATIVE_THRESHOLD = 0.5  # 小于此值为负面，中间为中性

    def __init__(self, collector: QQMusicCollector):
        self.collector = collector
        self._snownlp_initialized = False

    def _init_snownlp(self):
        """延迟加载 SnowNLP"""
        if not self._snownlp_initialized:
            try:
                from snownlp import SnowNLP
                self.SnowNLP = SnowNLP
                self._snownlp_initialized = True
            except ImportError as e:
                print(f"加载 SnowNLP 失败：{e}")
                self._snownlp_initialized = True

    def predict(self, text: str) -> Tuple[str, float]:
        """
        预测文本情感
        使用 SnowNLP 进行情感分析
        返回：(情感标签，置信度)
        情感标签：'positive' (正面), 'negative' (负面), 'neutral' (中性)
        """
        self._init_snownlp()

        try:
            from snownlp import SnowNLP
            s = SnowNLP(text)
            score = s.sentiments  # 返回 0~1 之间的情感分数

            # 根据阈值判断情感标签
            if score >= self.POSITIVE_THRESHOLD:
                return 'positive', round(score, 4)
            elif score <= self.NEGATIVE_THRESHOLD:
                return 'negative', round(1 - score, 4)  # 置信度取反
            else:
                # 中性：取距离中间值的距离作为置信度
                confidence = 0.5 - abs(score - 0.5)
                return 'neutral', round(confidence, 4)
        except Exception as e:
            print(f"SnowNLP 预测失败：{e}")
            return 'neutral', 0.5

    def predict_batch(self, texts: List[str]) -> List[Tuple[str, float]]:
        """
        批量预测文本情感
        返回：[(情感标签，置信度), ...]
        """
        return [self.predict(text) for text in texts]


# ==================== 分析结果校验模块 ====================

class AnalysisValidator:
    """
    分析结果校验模块
    - 对比模型输出结果与人工标注结果
    - 确保情感分类准确率
    - 确保热点排名合理性
    - 修正模型参数以提升分析精度
    """

    def __init__(self):
        self._validation_results: Dict[str, Any] = {}

    def validate_sentiment_accuracy(self, predictions: List[Tuple[str, str]],
                                    ground_truth: List[Tuple[str, str]],
                                    save_to_db: bool = True) -> Dict[str, float]:
        """
        验证情感分类准确率
        predictions: [(text, predicted_label)]
        ground_truth: [(text, true_label)]
        """
        if len(predictions) != len(ground_truth):
            return {'error': '预测结果与真实标签数量不匹配'}

        # 计算整体准确率
        correct = sum(1 for p, g in zip(predictions, ground_truth) if p[1] == g[1])
        total = len(predictions)
        accuracy = correct / total if total > 0 else 0.0

        # 计算各类别准确率
        class_metrics: Dict[str, Dict] = defaultdict(lambda: {'tp': 0, 'fp': 0, 'fn': 0, 'tn': 0})

        for pred, truth in zip(predictions, ground_truth):
            pred_label, truth_label = pred[1], truth[1]
            for label in ['positive', 'negative', 'neutral']:
                if pred_label == label and truth_label == label:
                    class_metrics[label]['tp'] += 1
                elif pred_label == label and truth_label != label:
                    class_metrics[label]['fp'] += 1
                elif pred_label != label and truth_label == label:
                    class_metrics[label]['fn'] += 1
                else:
                    class_metrics[label]['tn'] += 1

        # 计算精确率、召回率、F1 分数
        metrics = {'overall_accuracy': round(accuracy, 4)}
        for label, m in class_metrics.items():
            tp, fp, fn = m['tp'], m['fp'], m['fn']
            precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
            recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
            f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0.0
            metrics[f'{label}_precision'] = round(precision, 4)
            metrics[f'{label}_recall'] = round(recall, 4)
            metrics[f'{label}_f1'] = round(f1, 4)

        self._validation_results['sentiment_accuracy'] = metrics

        return metrics

    def validate_ranking_reasonability(self, rankings: List[Dict],
                                       expected_top_n: List[str] = None,
                                       save_to_db: bool = True) -> Dict[str, Any]:
        """
        验证热点排名合理性
        rankings: 排名结果列表
        expected_top_n: 期望的前 N 名歌手/歌曲 ID（可选）
        """
        results = {
            'total_items': len(rankings),
            'score_distribution': {},
            'reasonability_score': 0.0,
        }

        if not rankings:
            return results

        scores = [r.get('hot_score', 0) for r in rankings]
        results['score_distribution'] = {
            'min': min(scores),
            'max': max(scores),
            'avg': round(sum(scores) / len(scores), 4),
            'std': round((sum((s - sum(scores)/len(scores))**2 for s in scores) / len(scores))**0.5, 4) if len(scores) > 1 else 0,
        }

        # 检查排名是否单调递减
        is_monotonic = all(scores[i] >= scores[i+1] for i in range(len(scores)-1))
        results['is_monotonic'] = is_monotonic

        # 如果有期望排名，计算重合度
        if expected_top_n:
            actual_top = [r.get('singer_id') or r.get('song_id') for r in rankings[:len(expected_top_n)]]
            overlap = len(set(actual_top) & set(expected_top_n))
            results['top_n_overlap'] = overlap
            results['overlap_ratio'] = round(overlap / len(expected_top_n), 4)

        # 合理性评分
        reasonability = 0.5
        if is_monotonic:
            reasonability += 0.3
        if results['score_distribution']['std'] > 0:
            reasonability += 0.2
        results['reasonability_score'] = round(reasonability, 4)

        self._validation_results['ranking_reasonability'] = results

        return results

    def adjust_model_params(self, analyzer: CommentSentimentAnalyzer,
                            validation_metrics: Dict[str, float],
                            save_to_db: bool = True) -> Dict[str, Any]:
        """
        根据验证结果调整模型参数
        """
        adjustments = {}

        # 如果某类别召回率低，增加该类别权重
        for label in ['positive', 'negative', 'neutral']:
            recall_key = f'{label}_recall'
            if recall_key in validation_metrics and validation_metrics[recall_key] < 0.6:
                old_weight = analyzer._model.class_weights.get(label, 1.0) if analyzer._model else 1.0
                new_weight = old_weight * 1.2
                adjustments[label] = {'old_weight': old_weight, 'new_weight': new_weight}
                if analyzer._model:
                    analyzer._model.class_weights[label] = new_weight

        self._validation_results['adjustments'] = adjustments

        return {
            'adjusted': len(adjustments) > 0,
            'adjustments': adjustments,
            'model_updated': analyzer._model is not None and len(adjustments) > 0,
        }


class SingerHotAnalyzer:
    """
    歌手热度分析子模块
    基于歌手总播放量、粉丝数、歌曲数量、专辑数量、新增评论数等指标计算热度指数
    """

    def __init__(self, collector: 'QQMusicCollector'):
        self.collector = collector
        self._singer_stats: Dict[str, Dict] = {}

    def _calculate_singer_hot_score(
        self,
        total_play: int,
        fans: int,
        song_count: int,
        album_count: int,
        new_comments: int
    ) -> float:
        """
        计算歌手热度指数
        权重分配：
        - 总播放量 30%
        - 粉丝数 25%
        - 歌曲数量 15%
        - 专辑数量 10%
        - 新增评论数 20%
        """
        score = (
            (total_play / 1000000) * 0.30 +
            (fans / 10000) * 0.25 +
            (song_count / 10) * 0.15 +
            (album_count / 10) * 0.10 +
            (new_comments / 1000) * 0.20
        )
        return round(score, 2)

    async def analyze_singer(self, singer_mid: str) -> Optional[Dict[str, Any]]:
        """
        分析单个歌手热度数据
        """
        try:
            singer_data = await self.collector.get_singer_hot_data(singer_mid)
            if not singer_data:
                return None

            # 将 dataclass 转换为字典
            from dataclasses import asdict
            singer_dict = asdict(singer_data)

            hot_score = self._calculate_singer_hot_score(
                total_play=singer_dict.get('total_play_count', 0),
                fans=singer_dict.get('total_fans', 0),
                song_count=singer_dict.get('song_count', 0),
                album_count=singer_dict.get('album_count', 0),
                new_comments=singer_dict.get('new_comments', 0)
            )

            result = {
                **singer_dict,
                'hot_score': hot_score
            }
            self._singer_stats[singer_mid] = result
            return result
        except Exception as e:
            print(f"分析歌手 {singer_mid} 热度失败：{e}")
            return None

    async def generate_ranking(
        self,
        singer_mids: List[str] = None,
        top_n: int = 50
    ) -> List[Dict[str, Any]]:
        """
        生成歌手热度排名
        """
        if singer_mids is None:
            hot_songs = await self.collector.get_hot_songs_ranking(page=1, page_size=top_n)
            singer_mids = list(set([song.singer_mid for song in hot_songs if song.singer_mid]))

        ranking = []
        for singer_mid in singer_mids[:top_n]:
            result = await self.analyze_singer(singer_mid)
            if result:
                ranking.append(result)

        ranking.sort(key=lambda x: x.get('hot_score', 0), reverse=True)

        for i, item in enumerate(ranking):
            item['rank'] = i + 1

        return ranking[:top_n]


# ==================== 统一分析接口 ====================

class QQMusicHotAnalyzer:
    """
    QQ 音乐热度分析统一接口
    整合四个子模块，提供完整分析流程
    """

    def __init__(self):
        self.collector = QQMusicCollector()
        self.play_analyzer = PlayCountHotAnalyzer(self.collector)
        self.sentiment_analyzer = CommentSentimentAnalyzer(self.collector)
        self.singer_analyzer = SingerHotAnalyzer(self.collector)
        self.validator = AnalysisValidator()

    async def full_analysis(self, song_ids: List[str] = None,
                            top_n: int = 30) -> Dict[str, Any]:
        """
        执行完整热度分析
        """
        results = {}

        # 1. 播放量热点分析
        if song_ids is None:
            hot_songs = await self.collector.get_hot_songs_ranking(page=1, page_size=top_n)
            song_ids = [s.song_id for s in hot_songs[:top_n]]

        play_results = await self.play_analyzer.analyze_batch(song_ids, top_n)
        results['play_count_analysis'] = {
            'daily_chart': [r.to_dict() for r in self.play_analyzer.generate_daily_hot_chart(top_n=top_n)],
            'song_trends': {k: v.to_dict() for k, v in play_results.items()}
        }

        # 2. 评论情感分析
        sentiment_results = {}
        for song_id in song_ids[:10]:  # 限制数量
            comments = await self.collector.get_song_comments(song_id)
            if comments:
                sentiment_results[song_id] = self.sentiment_analyzer.analyze_song_comments(song_id, comments)
        results['sentiment_analysis'] = sentiment_results

        # 3. 歌手热度分析
        singer_rankings = await self.singer_analyzer.generate_ranking(top_n=top_n)
        results['singer_hotness'] = singer_rankings

        return results


# ==================== 工具函数 ====================

def export_to_json(data: Any, file_path: str) -> bool:
    """导出数据到 JSON 文件"""
    try:
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        return True
    except Exception:
        return False


def export_to_csv(data: List[Dict], file_path: str) -> bool:
    """导出数据到 CSV 文件"""
    try:
        if not data:
            return False
        headers = list(data[0].keys())
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(','.join(headers) + '\n')
            for row in data:
                f.write(','.join(str(row.get(h, '')) for h in headers) + '\n')
        return True
    except Exception:
        return False
