from rest_framework import serializers
from .models import (
    HotSongRanking, NewSongRanking, RisingSongRanking, PopularIndexRanking,
    DailyHotRecord, SongSentimentStats, QQMusicComment, SingerInfo
)


class HotSongRankingSerializer(serializers.ModelSerializer):
    class Meta:
        model = HotSongRanking
        fields = '__all__'


class NewSongRankingSerializer(serializers.ModelSerializer):
    class Meta:
        model = NewSongRanking
        fields = '__all__'


class RisingSongRankingSerializer(serializers.ModelSerializer):
    class Meta:
        model = RisingSongRanking
        fields = '__all__'


class PopularIndexRankingSerializer(serializers.ModelSerializer):
    class Meta:
        model = PopularIndexRanking
        fields = '__all__'


class DailyHotRecordSerializer(serializers.ModelSerializer):
    class Meta:
        model = DailyHotRecord
        fields = '__all__'


class SongSentimentStatsSerializer(serializers.ModelSerializer):
    class Meta:
        model = SongSentimentStats
        fields = '__all__'


class QQMusicCommentSerializer(serializers.ModelSerializer):
    class Meta:
        model = QQMusicComment
        fields = '__all__'


class SingerInfoSerializer(serializers.ModelSerializer):
    """歌手详细信息序列化器"""
    class Meta:
        model = SingerInfo
        fields = '__all__'
