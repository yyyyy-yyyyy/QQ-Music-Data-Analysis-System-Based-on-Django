from django.urls import path
from .views import (
    # 榜单数据 API
    get_ranking_list,
    collect_ranking_by_type,
    # 热点分析 API
    daily_hot_analysis,
    # 情感分析 API
    sentiment_analysis,
    analyze_all_sentiment,
    # 评论管理 API
    collect_song_comments,
    get_song_comments,
    # 歌手一览 API
    get_singer_list_local,
    sync_singer_to_db,
    get_singer_songs,
    get_singer_by_mid,
    get_singer_mid_by_song_id,
    # 词云 API
    get_comment_wordcloud,
    # 数据分析表 API
    get_data_analysis_tables,
    # 情感柱状图 API
    get_song_sentiment_chart,
    # 歌手涨粉率 API
    get_singer_fans_growth,
    # 歌手粉丝饼状图 API
    get_singer_fans_pie,
    # 歌手歌曲饼状图 API
    get_singer_song_pie,
)

urlpatterns = [
    # 榜单数据
    path('qqmusic/ranking/<str:ranking_type>/', get_ranking_list, name='get_ranking_list'),
    path('qqmusic/collect_ranking_by_type/', collect_ranking_by_type, name='collect_ranking_by_type'),

    # 热点分析
    path('qqmusic/daily_hot_analysis/', daily_hot_analysis, name='daily_hot_analysis'),

    # 情感分析
    path('qqmusic/sentiment_analysis/', sentiment_analysis, name='sentiment_analysis'),
    path('qqmusic/analyze_all_sentiment/', analyze_all_sentiment, name='analyze_all_sentiment'),

    # 评论管理
    path('qqmusic/collect_song_comments/', collect_song_comments, name='collect_song_comments'),
    path('qqmusic/get_song_comments/', get_song_comments, name='get_song_comments'),

    # 歌手一览
    path('qqmusic/singer_list_local/', get_singer_list_local, name='get_singer_list_local'),
    path('qqmusic/sync_singer_to_db/', sync_singer_to_db, name='sync_singer_to_db'),
    path('qqmusic/singer_songs/', get_singer_songs, name='get_singer_songs'),
    path('qqmusic/get_singer_by_mid/', get_singer_by_mid, name='get_singer_by_mid'),
    path('qqmusic/get_singer_mid_by_song_id/', get_singer_mid_by_song_id, name='get_singer_mid_by_song_id'),

    # 词云
    path('qqmusic/get_comment_wordcloud/', get_comment_wordcloud, name='get_comment_wordcloud'),

    # 数据分析表
    path('qqmusic/get_data_analysis_tables/', get_data_analysis_tables, name='get_data_analysis_tables'),

    # 情感柱状图
    path('qqmusic/get_song_sentiment_chart/', get_song_sentiment_chart, name='get_song_sentiment_chart'),

    # 歌手涨粉率
    path('qqmusic/get_singer_fans_growth/', get_singer_fans_growth, name='get_singer_fans_growth'),

    # 歌手粉丝饼状图
    path('qqmusic/get_singer_fans_pie/', get_singer_fans_pie, name='get_singer_fans_pie'),

    # 歌手歌曲饼状图
    path('qqmusic/get_singer_song_pie/', get_singer_song_pie, name='get_singer_song_pie'),
]
