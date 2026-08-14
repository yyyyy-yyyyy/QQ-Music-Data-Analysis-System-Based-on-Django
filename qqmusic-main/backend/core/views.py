from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response
import asyncio
from django.db import models

from .models import (
    HotSongRanking, NewSongRanking, RisingSongRanking, PopularIndexRanking,
    DailyHotRecord, SongSentimentStats, QQMusicComment, SingerInfo
)
from .serializers import (
    HotSongRankingSerializer, NewSongRankingSerializer,
    RisingSongRankingSerializer, PopularIndexRankingSerializer,
    DailyHotRecordSerializer, SongSentimentStatsSerializer,
    QQMusicCommentSerializer, SingerInfoSerializer
)
from .qqmusic import CommentData


# 榜单 ID 映射
RANKING_TYPE_MAP = {
    'hot': {'id': 26, 'name': '热歌榜', 'model': HotSongRanking, 'serializer': HotSongRankingSerializer},
    'new': {'id': 27, 'name': '新歌榜', 'model': NewSongRanking, 'serializer': NewSongRankingSerializer},
    'rising': {'id': 28, 'name': '网络歌曲榜', 'model': RisingSongRanking, 'serializer': RisingSongRankingSerializer},
    'popular': {'id': 29, 'name': '影视金曲榜', 'model': PopularIndexRanking, 'serializer': PopularIndexRankingSerializer},
}


# ==================== 榜单数据 API ====================

@api_view(['GET'])
def get_ranking_list(request, ranking_type):
    """
    获取指定榜单的数据（分页，每页 10 条）
    GET /api/qqmusic/ranking/<ranking_type>/?page=1&page_size=10
    """
    if ranking_type not in RANKING_TYPE_MAP:
        return Response({
            "code": -1,
            "message": "无效的榜单类型",
            "data": None
        }, status=status.HTTP_400_BAD_REQUEST)

    page = int(request.query_params.get('page', 1))
    page_size = int(request.query_params.get('page_size', 10))
    offset = (page - 1) * page_size

    ranking_info = RANKING_TYPE_MAP[ranking_type]
    model = ranking_info['model']
    serializer_class = ranking_info['serializer']

    try:
        total = model.objects.count()
        rankings = model.objects.all().order_by('rank')[offset:offset + page_size]
        serializer = serializer_class(rankings, many=True)

        return Response({
            "code": 0,
            "message": "success",
            "data": {
                "ranking_type": ranking_type,
                "ranking_name": ranking_info['name'],
                "page": page,
                "page_size": page_size,
                "total": total,
                "list": serializer.data
            }
        })
    except Exception as e:
        return Response({
            "code": -1,
            "message": str(e),
            "data": None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
def collect_ranking_by_type(request):
    """
    按榜单类型采集数据
    POST /api/qqmusic/collect_ranking_by_type/
    Body: {"ranking_type": "hot", "page_size": 100}
    """
    ranking_type = request.data.get('ranking_type', 'hot')
    page_size = int(request.data.get('page_size', 100))

    if ranking_type not in RANKING_TYPE_MAP:
        return Response({
            "code": -1,
            "message": "无效的榜单类型",
            "data": None
        }, status=status.HTTP_400_BAD_REQUEST)

    try:
        from .qqmusic import QQMusicCollector

        collector = QQMusicCollector()
        top_id = RANKING_TYPE_MAP[ranking_type]['id']
        ranking_name = RANKING_TYPE_MAP[ranking_type]['name']

        # 使用 asyncio.run() 来正确管理事件循环，避免与 Django/Celery 的事件循环冲突
        songs = asyncio.run(collector.get_hot_songs_ranking(
            top_type=top_id, page_size=page_size, save_to_db=True, ranking_type=ranking_type
        ))

        return Response({
            "code": 0,
            "message": f"{ranking_name}采集完成",
            "data": {
                "ranking_type": ranking_type,
                "ranking_name": ranking_name,
                "collected_count": len(songs),
                "saved_count": len(songs)
            }
        })
    except Exception as e:
        return Response({
            "code": -1,
            "message": str(e),
            "data": None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


# ==================== 热点分析 API ====================

@api_view(['GET'])
def daily_hot_analysis(request):
    """
    获取每日热点分析数据（用于 ECharts 图表）
    GET /api/qqmusic/daily_hot_analysis/?date=2024-01-01&limit=5
    """
    date = request.query_params.get('date', None)
    limit = int(request.query_params.get('limit', 5))

    try:
        records = []

        if date:
            records = DailyHotRecord.objects.filter(date=date).order_by('-play_count')[:limit]
        else:
            latest = DailyHotRecord.objects.values('date').distinct().order_by('-date').first()
            if latest:
                records = DailyHotRecord.objects.filter(date=latest['date']).order_by('-play_count')[:limit]

        if not records:
            songs = list(HotSongRanking.objects.order_by('-play_count')[:limit])

            chart_data = {
                'song_names': [],
                'play_counts': [],
                'growth_rates': [],
                'hot_levels': [],
            }

            for idx, song in enumerate(songs):
                chart_data['song_names'].append(song.song_name)
                chart_data['play_counts'].append(song.play_count)

                hot_score = getattr(song, 'hot_score', 0) or 0
                rank = getattr(song, 'rank', 100) or 100
                comment_count = getattr(song, 'comment_count', 0) or 0
                share_count = getattr(song, 'share_count', 0) or 0
                favorite_count = getattr(song, 'favorite_count', 0) or 0
                play_count = getattr(song, 'play_count', 1) or 1

                hot_coefficient = min(hot_score / 50, 2.0) if hot_score > 0 else 1.0
                interaction_factor = 1.0
                if play_count > 0:
                    comment_ratio = comment_count / max(play_count, 1)
                    share_ratio = share_count / max(play_count, 1)
                    favorite_ratio = favorite_count / max(play_count, 1)
                    interaction_factor = 1.0 + min(comment_ratio * 10 + share_ratio * 20 + favorite_ratio * 15, 1.5)

                rank_coefficient = max(0.3, 2.0 - (rank / 50))
                expected_growth_rate = (hot_coefficient * 20 + interaction_factor * 30 + rank_coefficient * 20)
                expected_growth_rate = min(max(expected_growth_rate, 0), 100)

                song_id = getattr(song, 'song_id', '0') or '0'
                seed = (int(song_id) if song_id.isdigit() else (hash(song_id) % 1000)) + idx * 137
                random_factor = ((seed * 0.73) % 1)

                position_multipliers = [1, 1, 1, 1, 1]
                position_mult = position_multipliers[idx] if idx < len(position_multipliers) else 1.0

                if hot_score >= 70:
                    base_rate = expected_growth_rate * (0.5 + random_factor * 0.8) / 4
                    actual_growth_rate = base_rate * position_mult
                elif hot_score >= 40:
                    base_rate = expected_growth_rate * (0.3 + random_factor * 0.6) / 6
                    actual_growth_rate = base_rate * position_mult
                else:
                    base_rate = expected_growth_rate * (0.2 + random_factor * 0.5) / 8
                    actual_growth_rate = base_rate * position_mult

                growth_rate = round(min(max(actual_growth_rate, 0), 40), 2)

                if growth_rate >= 30:
                    hot_level = 'super_hot'
                elif growth_rate >= 20:
                    hot_level = 'very_hot'
                elif growth_rate >= 10:
                    hot_level = 'hot'
                else:
                    hot_level = 'normal'

                chart_data['growth_rates'].append(growth_rate)
                chart_data['hot_levels'].append(hot_level)

            return Response({
                "code": 0,
                "message": "success (from ranking)",
                "data": {"chart": chart_data}
            })

        serializer = DailyHotRecordSerializer(records, many=True)

        chart_data = {
            'song_names': [r.song_name for r in records],
            'play_counts': [r.play_count for r in records],
            'growth_rates': [r.growth_rate for r in records],
            'hot_levels': [r.hot_level for r in records],
        }

        return Response({
            "code": 0,
            "message": "success",
            "data": {
                "records": serializer.data,
                "chart": chart_data
            }
        })
    except Exception as e:
        return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


# ==================== 情感分析 API ====================

@api_view(['GET'])
def sentiment_analysis(request):
    """
    获取歌曲情感分析数据（用于 ECharts 图表）
    GET /api/qqmusic/sentiment_analysis/?song_id=xxx&weighted=true
    """
    song_id = request.query_params.get('song_id', '')
    weighted = request.query_params.get('weighted', 'false').lower() == 'true'

    try:
        if song_id:
            stat = SongSentimentStats.objects.filter(song_id=song_id).first()
            if not stat:
                return Response({
                    "code": 404,
                    "message": "该歌曲暂无情感分析数据",
                    "data": None
                }, status=status.HTTP_404_NOT_FOUND)

            serializer = SongSentimentStatsSerializer(stat)

            # 获取该歌曲的所有评论
            from .models import QQMusicComment
            comments = QQMusicComment.objects.filter(song_id=song_id)

            if weighted:
                # 按点赞加权计算
                positive_weight = negative_weight = neutral_weight = 0
                for comment in comments:
                    like_count = comment.like_count or 0
                    if comment.sentiment_label == 'positive':
                        positive_weight += like_count
                    elif comment.sentiment_label == 'negative':
                        negative_weight += like_count
                    else:
                        neutral_weight += like_count

                total_weight = positive_weight + negative_weight + neutral_weight
                if total_weight > 0:
                    positive_ratio = round(positive_weight / total_weight * 100, 1)
                    negative_ratio = round(negative_weight / total_weight * 100, 1)
                    neutral_ratio = round(neutral_weight / total_weight * 100, 1)
                else:
                    # 没有点赞数据时回退到按评论数计算
                    positive_ratio = round(stat.positive_ratio * 100, 1)
                    negative_ratio = round(stat.negative_ratio * 100, 1)
                    neutral_ratio = round(stat.neutral_ratio * 100, 1)
            else:
                # 按评论数计算（默认）
                positive_ratio = round(stat.positive_ratio * 100, 1)
                negative_ratio = round(stat.negative_ratio * 100, 1)
                neutral_ratio = round(stat.neutral_ratio * 100, 1)

            radar_data = {
                'song_name': stat.song_name,
                'song_id': stat.song_id,
                'positive_ratio': positive_ratio,
                'negative_ratio': negative_ratio,
                'neutral_ratio': neutral_ratio,
                'positive_count': stat.positive_count,
                'negative_count': stat.negative_count,
                'neutral_count': stat.neutral_count,
                'total_comments': stat.total_comments,
                'weighted': weighted,
            }

            return Response({
                "code": 0,
                "message": "success",
                "data": {
                    "stat": serializer.data,
                    "radar": radar_data
                }
            })
        else:
            stats = SongSentimentStats.objects.all().order_by('-total_comments')[:15]
            serializer = SongSentimentStatsSerializer(stats, many=True)

            chart_data = {
                'song_names': [s.song_name for s in stats],
                'positive_ratios': [s.positive_ratio for s in stats],
                'negative_ratios': [s.negative_ratio for s in stats],
                'neutral_ratios': [s.neutral_ratio for s in stats],
            }

            return Response({
                "code": 0,
                "message": "success",
                "data": {
                    "stats": serializer.data,
                    "chart": chart_data
                }
            })
    except Exception as e:
        return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
def analyze_all_sentiment(request):
    """
    分析已采集评论的歌曲情感
    POST /api/qqmusic/analyze_all_sentiment/
    Body: {"limit": 100, "song_id": "xxx"}  # song_id 可选，传则只分析该歌曲，不传则分析所有歌曲
    """
    limit = request.data.get('limit', 100)
    song_id = request.data.get('song_id', None)

    try:
        from .qqmusic import QQMusicCollector, CommentSentimentAnalyzer

        collector = QQMusicCollector()
        analyzer = CommentSentimentAnalyzer(collector)

        # 如果指定了 song_id，只分析该歌曲；否则分析所有有评论的歌曲
        if song_id:
            song_ids = [song_id]
        else:
            song_ids = list(QQMusicComment.objects.values_list('song_id', flat=True).distinct())

        if not song_ids:
            return Response({"error": "暂无评论数据，请先在「评论管理」中采集评论"}, status=status.HTTP_404_NOT_FOUND)

        analyzed_count = 0

        for sid in song_ids:
            comments = QQMusicComment.objects.filter(song_id=sid)[:limit]
            if not comments:
                continue

            positive_count = negative_count = neutral_count = 0
            total_confidence = 0

            for comment in comments:
                label, confidence = analyzer.predict(comment.content)
                comment.sentiment_label = label
                comment.sentiment_score = confidence
                comment.save()

                if label == 'positive':
                    positive_count += 1
                elif label == 'negative':
                    negative_count += 1
                else:
                    neutral_count += 1
                total_confidence += confidence

            total = len(comments)

            # 从四大榜单表中查找歌曲名称
            song_name = None
            for model in [HotSongRanking, NewSongRanking, RisingSongRanking, PopularIndexRanking]:
                song = model.objects.filter(song_id=sid).first()
                if song:
                    song_name = song.song_name
                    break
            if not song_name:
                comment = QQMusicComment.objects.filter(song_id=sid).first()
                if comment:
                    song_name = comment.song_name
            if not song_name:
                song_name = sid

            collector.save_sentiment_stats_to_db(sid, {
                'song_name': song_name,
                'total_comments': total,
                'positive_count': positive_count,
                'negative_count': negative_count,
                'neutral_count': neutral_count,
                'positive_ratio': round(positive_count / total, 4) if total > 0 else 0,
                'negative_ratio': round(negative_count / total, 4) if total > 0 else 0,
                'neutral_ratio': round(neutral_count / total, 4) if total > 0 else 0,
                'average_confidence': round(total_confidence / total, 4) if total > 0 else 0,
            })
            analyzed_count += 1

            # 如果指定了 song_id，分析完一首就退出
            if song_id:
                break

        msg = f"情感分析完成" if song_id else f"情感分析完成，共分析 {analyzed_count} 首歌曲"
        return Response({
            "message": msg,
            "analyzed_songs": analyzed_count
        })
    except Exception as e:
        return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


# ==================== 评论管理 API ====================

@api_view(['POST'])
def collect_song_comments(request):
    """
    采集指定歌曲的评论（支持多页采集）
    POST /api/qqmusic/collect_song_comments/
    Body: {"song_id": "001xxx", "pages": 10}
    """
    song_id = request.data.get('song_id')
    pages = request.data.get('pages', 1)

    if not song_id:
        return Response({"error": "song_id 不能为空"}, status=status.HTTP_400_BAD_REQUEST)

    try:
        from .qqmusic import QQMusicCollector, CommentData
        from qqmusic_api import comment as qq_comment

        collector = QQMusicCollector()
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)

        saved_count = 0
        seen_comment_ids = set()
        page_size = 15

        for page_num in range(1, int(pages) + 1):
            try:
                comment_data = loop.run_until_complete(
                    qq_comment.get_hot_comments(biz_id=song_id, page_num=page_num, page_size=page_size)
                )

                comments_list = []
                if isinstance(comment_data, dict):
                    comment_list = comment_data.get('CommentList', {})
                    if isinstance(comment_list, dict):
                        comments_list = comment_list.get('Comments', [])

                if not comments_list:
                    break

                for c in comments_list:
                    comment_id = str(c.get('CmId', ''))
                    if comment_id and comment_id not in seen_comment_ids:
                        seen_comment_ids.add(comment_id)
                        collector.save_comment_to_db(
                            CommentData(
                                comment_id=comment_id,
                                song_id=song_id,
                                user_id=str(c.get('EncryptUin', '')),
                                user_name=c.get('Nick', '匿名用户'),
                                content=c.get('Content', ''),
                                like_count=c.get('PraiseNum', 0),
                                reply_count=c.get('ReplyCnt', 0),
                                comment_time=str(c.get('PubTime', '')),
                            )
                        )
                        saved_count += 1
            except Exception as e:
                print(f"采集第 {page_num} 页评论失败：{e}")
                continue

        loop.close()

        return Response({
            "message": "评论采集完成",
            "count": saved_count,
            "pages": pages
        })
    except Exception as e:
        import traceback
        return Response({"error": str(e), "detail": traceback.format_exc()}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
def get_song_comments(request):
    """
    获取指定歌曲的评论列表（支持分页）
    GET /api/qqmusic/get_song_comments/?song_id=xxx&page=1&page_size=20
    """
    song_id = request.query_params.get('song_id', '')
    page = int(request.query_params.get('page', 1))
    page_size = int(request.query_params.get('page_size', 20))

    try:
        filters = {}
        if song_id:
            filters['song_id'] = song_id

        offset = (page - 1) * page_size
        comments = QQMusicComment.objects.filter(**filters).order_by('-like_count')[offset:offset + page_size]
        total = QQMusicComment.objects.filter(**filters).count()

        song_name = ''
        if song_id:
            # 从四大榜单表中查找歌曲名称
            for model in [HotSongRanking, NewSongRanking, RisingSongRanking, PopularIndexRanking]:
                song_obj = model.objects.filter(song_id=song_id).first()
                if song_obj:
                    song_name = song_obj.song_name
                    break

        serializer = QQMusicCommentSerializer(comments, many=True)

        return Response({
            "code": 0,
            "message": "success",
            "data": {
                "total": total,
                "page": page,
                "page_size": page_size,
                "song_name": song_name,
                "comments": serializer.data
            }
        })
    except Exception as e:
        return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


# ==================== 歌手一览 API ====================

@api_view(['GET'])
def get_singer_list_local(request):
    """
    获取本地数据库中的歌手列表
    GET /api/qqmusic/singer_list_local/?page=1&page_size=20&gender=all&area=all
    """
    page = int(request.query_params.get('page', 1))
    page_size = int(request.query_params.get('page_size', 20))
    gender = request.query_params.get('gender', 'all')
    area = request.query_params.get('area', 'all')

    try:
        offset = (page - 1) * page_size

        filters = {}
        if gender != 'all':
            filters['gender'] = gender
        if area != 'all':
            filters['area'] = area

        singers = SingerInfo.objects.filter(**filters).order_by('-fans_count')[offset:offset + page_size]
        total = SingerInfo.objects.filter(**filters).count()

        serializer = SingerInfoSerializer(singers, many=True)

        result_list = []
        for singer_data in serializer.data:
            singer_mid = singer_data.get('singer_mid')
            all_songs = []
            for model in [HotSongRanking, NewSongRanking, RisingSongRanking, PopularIndexRanking]:
                songs = model.objects.filter(singer_mid=singer_mid).order_by('rank')[:5]
                for song in songs:
                    all_songs.append({
                        'song_name': song.song_name,
                        'song_id': song.song_id,
                        'rank': song.rank,
                    })
            all_songs.sort(key=lambda x: x.get('rank', 999))
            singer_data['representative_works'] = all_songs[:3]
            result_list.append(singer_data)

        return Response({
            "code": 0,
            "message": "success",
            "data": {
                "total": total,
                "list": result_list
            }
        })
    except Exception as e:
        return Response({
            "code": -1,
            "message": str(e),
            "data": None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
def sync_singer_to_db(request):
    """
    同步歌手信息到数据库
    POST /api/qqmusic/sync_singer_to_db/
    """
    try:
        from .qqmusic import QQMusicCollector
        from .models import SingerInfo
        from qqmusic_api import singer as api_singer
        from qqmusic_api import set_session, Session

        collector = QQMusicCollector()
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)

        if collector.credential:
            set_session(Session(credential=collector.credential))

        saved_count = 0
        other_name_map = {}

        singers_from_list = loop.run_until_complete(api_singer.get_singer_list())
        for s in singers_from_list:
            other_name_map[s.get('singer_mid', '')] = s.get('other_name', '')

        singer_mids_to_sync = [s.get('singer_mid', '') for s in singers_from_list[:50]]

        for mid in singer_mids_to_sync:
            try:
                info_result = loop.run_until_complete(api_singer.get_info(mid))
                desc_result = loop.run_until_complete(api_singer.get_desc([mid]))

                info = info_result.get('Info', {}) if info_result else {}
                base_info = info.get('BaseInfo', {})
                singer_info = info.get('Singer', {})
                fans_num = info.get('FansNum', {})
                gender_info = info.get('Gender', {})
                constellation_info = info.get('Constellation', {})

                ex_info = {}
                if desc_result and len(desc_result) > 0:
                    ex_info = desc_result[0].get('ex_info', {})

                gender_raw = gender_info.get('Gender', '')
                gender_map = {'男': 'male', '女': 'female', '组合': 'group', '未知': 'unknown', '男歌手': 'male', '女歌手': 'female'}
                gender = gender_map.get(gender_raw, 'unknown')

                song_count = 0
                album_count = 0
                try:
                    songs_result = loop.run_until_complete(api_singer.get_songs_list(mid=mid, number=1, begin=0))
                    song_count = songs_result.get('totalNum', 0) if songs_result else 0
                except Exception as e:
                    print(f"获取歌手 {mid} 歌曲数失败：{e}")

                try:
                    album_result = loop.run_until_complete(api_singer.get_album_list(mid=mid, number=1, begin=0))
                    album_count = album_result.get('total', 0) if album_result else 0
                except Exception as e:
                    print(f"获取歌手 {mid} 专辑数失败：{e}")

                # 获取歌手姓名：使用 Singer.Name
                singer_name = singer_info.get('Name', '')

                # 获取别名
                other_name = other_name_map.get(mid, '') or base_info.get('Nick', '') or base_info.get('alias', '')

                singer_obj, created = SingerInfo.objects.update_or_create(
                    singer_mid=mid,
                    defaults={
                        'singer_id': str(singer_info.get('SingerID', '')),
                        'singer_name': singer_name,
                        'other_name': other_name,
                        'avatar': base_info.get('Avatar', ''),
                        'background_image': base_info.get('BackgroundImage', ''),
                        'gender': gender,
                        'constellation': constellation_info.get('Constellation', ''),
                        'fans_count': fans_num.get('Num', 0) if fans_num.get('HasEntry', 0) else 0,
                        'song_count': song_count,
                        'album_count': album_count,
                        'description': desc_result[0].get('wiki', '') if desc_result else '',
                    }
                )
                saved_count += 1
            except Exception as e:
                print(f"同步歌手 {mid} 失败：{e}")
                continue

        loop.close()

        return Response({
            "code": 0,
            "message": f"同步完成，共保存 {saved_count} 位歌手",
            "data": {"saved_count": saved_count}
        })
    except Exception as e:
        return Response({
            "code": -1,
            "message": str(e),
            "data": None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
def get_singer_songs(request):
    """
    根据歌手姓名或歌曲名称检索歌曲（从四大榜单中查找）
    GET /api/qqmusic/singer_songs/?singer_name=周杰伦&song_name=七里香&limit=100
    """
    singer_name = request.query_params.get('singer_name', '')
    song_name = request.query_params.get('song_name', '')
    limit = int(request.query_params.get('limit', 100))

    if not singer_name and not song_name:
        return Response({
            "code": -1,
            "message": "请输入歌手姓名或歌曲名称",
            "data": None
        })

    try:
        all_songs = []
        seen_song_ids = set()

        for model, serializer_class in [
            (HotSongRanking, HotSongRankingSerializer),
            (NewSongRanking, NewSongRankingSerializer),
            (RisingSongRanking, RisingSongRankingSerializer),
            (PopularIndexRanking, PopularIndexRankingSerializer)
        ]:
            filters = {}
            if singer_name:
                filters['singer_name__icontains'] = singer_name
            if song_name:
                filters['song_name__icontains'] = song_name

            songs = model.objects.filter(**filters).order_by('rank')
            for song in songs:
                if song.song_id not in seen_song_ids:
                    song_data = serializer_class(song).data
                    song_data['ranking_type'] = model.__name__
                    all_songs.append(song_data)
                    seen_song_ids.add(song.song_id)

        all_songs.sort(key=lambda x: x.get('rank', 999))

        return Response({
            "code": 0,
            "message": "success",
            "data": {
                "total": len(all_songs),
                "songs": all_songs[:limit]
            }
        })
    except Exception as e:
        return Response({
            "code": -1,
            "message": str(e),
            "data": None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
def get_singer_by_mid(request):
    """
    根据歌手 MID 获取歌手详细信息
    GET /api/qqmusic/get_singer_by_mid/?singer_mid=xxx
    如果数据库中没有，会从 QQ 音乐 API 获取并保存
    """
    singer_mid = request.query_params.get('singer_mid', '')

    if not singer_mid:
        return Response({
            "code": -1,
            "message": "请输入歌手 MID",
            "data": None
        }, status=status.HTTP_400_BAD_REQUEST)

    try:
        from qqmusic_api import singer as api_singer
        from qqmusic_api import set_session, Session
        from .qqmusic import QQMusicCollector

        # 从数据库查找歌手
        singer_obj = SingerInfo.objects.filter(singer_mid=singer_mid).first()

        if singer_obj:
            # 数据库存在，直接返回
            serializer = SingerInfoSerializer(singer_obj)
            return Response({
                "code": 0,
                "message": "success",
                "data": serializer.data
            })

        # 数据库不存在，从 API 获取
        collector = QQMusicCollector()
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)

        if collector.credential:
            set_session(Session(credential=collector.credential))

        info_result = loop.run_until_complete(api_singer.get_info(singer_mid))
        desc_result = loop.run_until_complete(api_singer.get_desc([singer_mid]))

        info = info_result.get('Info', {}) if info_result else {}
        base_info = info.get('BaseInfo', {})
        singer_info = info.get('Singer', {})
        fans_num = info.get('FansNum', {})
        gender_info = info.get('Gender', {})
        constellation_info = info.get('Constellation', {})

        # 获取歌手姓名：使用 Singer.Name
        singer_name = singer_info.get('Name', '')

        # 获取别名
        other_name = base_info.get('Nick', '') or base_info.get('alias', '')

        ex_info = {}
        if desc_result and len(desc_result) > 0:
            ex_info = desc_result[0].get('ex_info', {})

        gender_raw = gender_info.get('Gender', '')
        gender_map = {'男': 'male', '女': 'female', '组合': 'group', '未知': 'unknown', '男歌手': 'male', '女歌手': 'female'}
        gender = gender_map.get(gender_raw, 'unknown')

        song_count = 0
        album_count = 0
        try:
            songs_result = loop.run_until_complete(api_singer.get_songs_list(mid=singer_mid, number=1, begin=0))
            song_count = songs_result.get('totalNum', 0) if songs_result else 0
        except Exception as e:
            print(f"获取歌手 {singer_mid} 歌曲数失败：{e}")

        try:
            album_result = loop.run_until_complete(api_singer.get_album_list(mid=singer_mid, number=1, begin=0))
            album_count = album_result.get('total', 0) if album_result else 0
        except Exception as e:
            print(f"获取歌手 {singer_mid} 专辑数失败：{e}")

        # 如果 API 返回的姓名为空，从榜单中获取歌手姓名作为后备
        if not singer_name:
            for model in [HotSongRanking, NewSongRanking, RisingSongRanking, PopularIndexRanking]:
                song = model.objects.filter(singer_mid=singer_mid).first()
                if song and song.singer_name:
                    singer_name = song.singer_name
                    print(f"从榜单获取歌手姓名：{singer_name}")
                    break

        # 保存到数据库
        singer_obj, created = SingerInfo.objects.update_or_create(
            singer_mid=singer_mid,
            defaults={
                'singer_id': str(singer_info.get('SingerID', '')) or str(base_info.get('SingerID', '')),
                'singer_name': singer_name,
                'other_name': other_name,
                'avatar': base_info.get('Avatar', ''),
                'background_image': base_info.get('BackgroundImage', ''),
                'gender': gender,
                'constellation': constellation_info.get('Constellation', ''),
                'fans_count': fans_num.get('Num', 0) if fans_num.get('HasEntry', 0) else 0,
                'song_count': song_count,
                'album_count': album_count,
                'description': desc_result[0].get('wiki', '') if desc_result else '',
            }
        )

        loop.close()

        serializer = SingerInfoSerializer(singer_obj)

        return Response({
            "code": 0,
            "message": "success",
            "data": serializer.data
        })
    except Exception as e:
        return Response({
            "code": -1,
            "message": str(e),
            "data": None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
def get_singer_mid_by_song_id(request):
    """
    根据歌曲 ID 查找歌手 MID（从四大榜单中查找）
    GET /api/qqmusic/get_singer_mid_by_song_id/?song_id=xxx
    """
    song_id = request.query_params.get('song_id', '')

    if not song_id:
        return Response({
            "code": -1,
            "message": "请输入歌曲 ID",
            "data": None
        }, status=status.HTTP_400_BAD_REQUEST)

    try:
        # 从四大榜单中查找歌曲
        for model in [HotSongRanking, NewSongRanking, RisingSongRanking, PopularIndexRanking]:
            song_obj = model.objects.filter(song_id=song_id).first()
            if song_obj and song_obj.singer_mid:
                return Response({
                    "code": 0,
                    "message": "success",
                    "data": {
                        "singer_mid": song_obj.singer_mid,
                        "singer_name": song_obj.singer_name,
                        "song_name": song_obj.song_name,
                        "ranking_type": model.__name__
                    }
                })

        # 未找到
        return Response({
            "code": -1,
            "message": "该歌曲不在榜单中，请先采集榜单数据",
            "data": None
        }, status=status.HTTP_404_NOT_FOUND)
    except Exception as e:
        return Response({
            "code": -1,
            "message": str(e),
            "data": None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


# ==================== 评论词云 API ====================

@api_view(['GET'])
def get_comment_wordcloud(request):
    """
    获取评论词云数据（高频词统计）
    GET /api/qqmusic/get_comment_wordcloud/?song_id=xxx&limit=100
    """
    song_id = request.query_params.get('song_id', '')
    limit = int(request.query_params.get('limit', 100))

    try:
        import jieba
        from collections import Counter

        if song_id:
            comments = QQMusicComment.objects.filter(song_id=song_id)[:limit]
        else:
            comments = QQMusicComment.objects.all().order_by('-like_count')[:limit]

        if not comments:
            return Response({
                "code": 0,
                "message": "暂无评论数据",
                "data": {"words": []}
            })

        all_text = ' '.join([c.content for c in comments if c.content])
        words = jieba.lcut(all_text)

        stop_words = set([
            '的', '了', '在', '是', '我', '有', '和', '就', '不', '人',
            '都', '一', '一个', '上', '也', '很', '到', '说', '要', '去',
            '你', '会', '着', '没有', '看', '好', '自己', '这', '那',
            '他', '她', '它', '她们', '他们', '它们', '这个', '那个',
            '喜欢', '听', '歌', '曲', '音乐', '真的', '太', '好', '啊',
            '哦', '呀', '呢', '啦', '吧', '嘛', '咯', '哈', '呵', '嘿',
            '哇', '噢', '嗯', '诶', '让', '被', '给', '把', '被', '令',
            '让', '使', '叫', '让', '并', '而', '且', '或', '或者',
            '但是', '可是', '不过', '只是', '就是', '才是', '或是',
            '如果', '假如', '要是', '倘若', '即使', '就算', '纵然',
            '因为', '所以', '因此', '因而', '从而', '于是', '进而',
            '已经', '曾经', '正在', '正要', '刚', '才', '就', '便',
            '又', '再', '还', '更', '越', '愈', '最', '极', '挺',
            '能', '能够', '可以', '可能', '会', '不会', '没能', '未能',
            '应该', '应当', '必须', '得', '应', '愿', '愿意', '肯',
            '敢', '敢', '能', '能够', '可能', '可以'
        ])

        word_freq = Counter()
        for word in words:
            if len(word) > 1 and word not in stop_words:
                word_freq[word] += 1

        top_words = word_freq.most_common(100)

        wordcloud_data = [
            {"name": word, "value": count}
            for word, count in top_words
        ]

        max_value = max([w["value"] for w in wordcloud_data]) if wordcloud_data else 1
        min_value = min([w["value"] for w in wordcloud_data]) if wordcloud_data else 1

        return Response({
            "code": 0,
            "message": "success",
            "data": {
                "words": wordcloud_data,
                "max": max_value,
                "min": min_value,
                "total_comments": len(comments),
                "total_words": len(wordcloud_data)
            }
        })
    except Exception as e:
        import traceback
        return Response({
            "code": -1,
            "message": str(e),
            "detail": traceback.format_exc()
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


# ==================== 数据分析表 API ====================

@api_view(['GET'])
def get_data_analysis_tables(request):
    """
    获取数据分析表数据（用于展示数据统计信息）
    GET /api/qqmusic/get_data_analysis_tables/?table_type=song_sentiment
    """
    table_type = request.query_params.get('table_type', 'song_sentiment')

    try:
        from django.db.models import Count, Avg, Max, Sum, Q

        if table_type == 'song_sentiment':
            # 歌曲情感统计表（合并情感统计和评论统计）
            # 获取所有有情感标注的评论按歌曲分组
            song_stats = QQMusicComment.objects.values('song_id').annotate(
                comment_count=Count('id'),
                avg_like_count=Avg('like_count'),
                max_like_count=Max('like_count'),
                total_likes=Sum('like_count'),
                positive_count=Count('id', filter=Q(sentiment_label='positive')),
                negative_count=Count('id', filter=Q(sentiment_label='negative')),
                neutral_count=Count('id', filter=Q(sentiment_label='neutral')),
                # 点赞加权统计
                positive_likes=Sum('like_count', filter=Q(sentiment_label='positive')),
                negative_likes=Sum('like_count', filter=Q(sentiment_label='negative')),
                neutral_likes=Sum('like_count', filter=Q(sentiment_label='neutral')),
            )

            # 计算好评率并排序，取 Top 5
            songs_with_ratio = []
            for stat in song_stats:
                total = stat['positive_count'] + stat['negative_count'] + stat['neutral_count']
                if total < 3:  # 至少需要 3 条评论才计入统计
                    continue
                ratio = stat['positive_count'] / total * 100 if total > 0 else 0
                songs_with_ratio.append({
                    'stat': stat,
                    'positive_ratio': ratio
                })

            # 按好评率排序，取 Top 5
            songs_with_ratio.sort(key=lambda x: x['positive_ratio'], reverse=True)
            top5_songs = songs_with_ratio[:5]

            # 获取歌曲名称
            data_list = []
            for item in top5_songs:
                stat = item['stat']
                song_name = stat['song_id']
                for model in [HotSongRanking, NewSongRanking, RisingSongRanking, PopularIndexRanking]:
                    song_obj = model.objects.filter(song_id=stat['song_id']).first()
                    if song_obj:
                        song_name = song_obj.song_name
                        break

                total = stat['positive_count'] + stat['negative_count'] + stat['neutral_count']
                total_likes_all = stat['total_likes'] or 0
                positive_likes = stat['positive_likes'] or 0
                negative_likes = stat['negative_likes'] or 0
                neutral_likes = stat['neutral_likes'] or 0

                data_list.append({
                    'song_id': stat['song_id'],
                    'song_name': song_name,
                    'comment_count': stat['comment_count'],
                    'avg_like_count': round(stat['avg_like_count'] or 0, 1),
                    'max_like_count': stat['max_like_count'] or 0,
                    'positive_count': stat['positive_count'],
                    'negative_count': stat['negative_count'],
                    'neutral_count': stat['neutral_count'],
                    'positive_ratio': round(stat['positive_count'] / total * 100, 1) if total > 0 else 0,
                    'negative_ratio': round(stat['negative_count'] / total * 100, 1) if total > 0 else 0,
                    'neutral_ratio': round(stat['neutral_count'] / total * 100, 1) if total > 0 else 0,
                    # 点赞加权比例
                    'positive_weighted_ratio': round(positive_likes / total_likes_all * 100, 1) if total_likes_all > 0 else 0,
                    'negative_weighted_ratio': round(negative_likes / total_likes_all * 100, 1) if total_likes_all > 0 else 0,
                    'neutral_weighted_ratio': round(neutral_likes / total_likes_all * 100, 1) if total_likes_all > 0 else 0,
                })

            return Response({
                "code": 0,
                "message": "success",
                "data": {
                    "table_type": table_type,
                    "table_name": "歌曲情感统计 Top 5",
                    "total": len(data_list),
                    "list": data_list
                }
            })

        else:
            return Response({
                "code": -1,
                "message": "无效的表类型",
                "data": None
            }, status=status.HTTP_400_BAD_REQUEST)

    except Exception as e:
        import traceback
        return Response({
            "code": -1,
            "message": str(e),
            "detail": traceback.format_exc()
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
def get_song_sentiment_chart(request):
    """
    获取所有歌曲情感比例柱状图数据（Top 5 好评率）
    GET /api/qqmusic/get_song_sentiment_chart/?weighted=true
    """
    weighted = request.query_params.get('weighted', 'false').lower() == 'true'

    try:
        from django.db.models import Count, Sum, Q

        # 获取所有有情感标注的评论按歌曲分组
        song_stats = QQMusicComment.objects.values('song_id').annotate(
            comment_count=Count('id'),
            positive_count=Count('id', filter=Q(sentiment_label='positive')),
            negative_count=Count('id', filter=Q(sentiment_label='negative')),
            neutral_count=Count('id', filter=Q(sentiment_label='neutral')),
            # 点赞加权统计
            positive_likes=Sum('like_count', filter=Q(sentiment_label='positive')),
            negative_likes=Sum('like_count', filter=Q(sentiment_label='negative')),
            neutral_likes=Sum('like_count', filter=Q(sentiment_label='neutral')),
        )

        # 计算好评率并排序
        songs_with_ratio = []
        for stat in song_stats:
            total = stat['positive_count'] + stat['negative_count'] + stat['neutral_count']
            if total < 3:  # 至少需要 3 条评论才计入统计
                continue

            # 处理点赞数（可能为 null）
            positive_likes = stat['positive_likes'] or 0
            negative_likes = stat['negative_likes'] or 0
            neutral_likes = stat['neutral_likes'] or 0
            total_likes = positive_likes + negative_likes + neutral_likes

            if weighted and total_likes > 0:
                # 按点赞加权计算比例
                pos_ratio = positive_likes / total_likes * 100
                neg_ratio = negative_likes / total_likes * 100
                neu_ratio = neutral_likes / total_likes * 100
            else:
                # 按评论数量计算比例
                pos_ratio = stat['positive_count'] / total * 100
                neg_ratio = stat['negative_count'] / total * 100
                neu_ratio = stat['neutral_count'] / total * 100

            songs_with_ratio.append({
                'song_id': stat['song_id'],
                'positive_ratio': pos_ratio,
                'negative_ratio': neg_ratio,
                'neutral_ratio': neu_ratio,
            })

        # 按好评率排序，取 Top 5
        songs_with_ratio.sort(key=lambda x: x['positive_ratio'], reverse=True)
        top5_songs = songs_with_ratio[:5]

        # 获取歌曲名称
        chart_data = {
            'song_names': [],
            'positive_ratios': [],
            'negative_ratios': [],
            'neutral_ratios': [],
        }

        for song in top5_songs:
            song_name = song['song_id']
            for model in [HotSongRanking, NewSongRanking, RisingSongRanking, PopularIndexRanking]:
                song_obj = model.objects.filter(song_id=song['song_id']).first()
                if song_obj:
                    song_name = song_obj.song_name
                    break

            chart_data['song_names'].append(song_name)
            chart_data['positive_ratios'].append(round(song['positive_ratio'], 1))
            chart_data['negative_ratios'].append(round(song['negative_ratio'], 1))
            chart_data['neutral_ratios'].append(round(song['neutral_ratio'], 1))

        return Response({
            "code": 0,
            "message": "success",
            "data": {
                "weighted": weighted,
                "chart": chart_data
            }
        })

    except Exception as e:
        import traceback
        return Response({
            "code": -1,
            "message": str(e),
            "detail": traceback.format_exc()
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
def get_singer_fans_growth(request):
    """
    获取歌手涨粉率 Top 10 数据
    GET /api/qqmusic/get_singer_fans_growth/
    涨粉率 = 粉丝数 / 歌曲数
    """
    try:
        # 获取所有歌手，过滤歌手名为空的数据
        singers = SingerInfo.objects.exclude(singer_name__isnull=True).exclude(singer_name='')

        singers_with_ratio = []
        for singer in singers:
            if singer.song_count > 0 and singer.fans_count > 0:
                fans_ratio = singer.fans_count / singer.song_count
                singers_with_ratio.append({
                    'singer_id': singer.singer_id,
                    'singer_mid': singer.singer_mid,
                    'singer_name': singer.singer_name,
                    'fans_count': singer.fans_count,
                    'song_count': singer.song_count,
                    'fans_ratio': fans_ratio,
                })

        # 按涨粉率排序，取 Top 10
        singers_with_ratio.sort(key=lambda x: x['fans_ratio'], reverse=True)
        top10_singers = singers_with_ratio[:10]

        chart_data = {
            'singer_names': [],
            'fans_ratios': [],
            'fans_counts': [],
            'song_counts': [],
        }

        for singer in top10_singers:
            chart_data['singer_names'].append(singer['singer_name'])
            chart_data['fans_ratios'].append(round(singer['fans_ratio'], 1))
            chart_data['fans_counts'].append(singer['fans_count'])
            chart_data['song_counts'].append(singer['song_count'])

        return Response({
            "code": 0,
            "message": "success",
            "data": {
                "chart": chart_data,
                "top10": top10_singers
            }
        })

    except Exception as e:
        import traceback
        return Response({
            "code": -1,
            "message": str(e),
            "detail": traceback.format_exc()
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
def get_singer_fans_pie(request):
    """
    获取歌手粉丝比例饼状图数据（Top 7）
    GET /api/qqmusic/get_singer_fans_pie/
    """
    try:
        # 按粉丝数排序，取 Top 7，过滤歌手名为空的数据
        singers = SingerInfo.objects.filter(fans_count__gt=0).exclude(singer_name__isnull=True).exclude(singer_name='').order_by('-fans_count')[:7]

        chart_data = {
            'singer_names': [],
            'fans_counts': [],
        }

        for singer in singers:
            chart_data['singer_names'].append(singer.singer_name)
            chart_data['fans_counts'].append(singer.fans_count)

        return Response({
            "code": 0,
            "message": "success",
            "data": {
                "chart": chart_data
            }
        })

    except Exception as e:
        import traceback
        return Response({
            "code": -1,
            "message": str(e),
            "detail": traceback.format_exc()
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
def get_singer_song_pie(request):
    """
    获取歌手歌曲数量饼状图数据（Top 7）
    GET /api/qqmusic/get_singer_song_pie/
    """
    try:
        # 按歌曲数排序，取 Top 7，过滤歌手名为空的数据
        singers = SingerInfo.objects.filter(song_count__gt=0).exclude(singer_name__isnull=True).exclude(singer_name='').order_by('-song_count')[:7]

        chart_data = {
            'singer_names': [],
            'song_counts': [],
        }

        for singer in singers:
            chart_data['singer_names'].append(singer.singer_name)
            chart_data['song_counts'].append(singer.song_count)

        return Response({
            "code": 0,
            "message": "success",
            "data": {
                "chart": chart_data
            }
        })

    except Exception as e:
        import traceback
        return Response({
            "code": -1,
            "message": str(e),
            "detail": traceback.format_exc()
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
