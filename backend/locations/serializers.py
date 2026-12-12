from rest_framework import serializers


class LocationSerializer(serializers.Serializer):
    id = serializers.CharField()
    name = serializers.CharField()
    aliases = serializers.ListField(child=serializers.CharField(), required=False)
    lat = serializers.FloatField()
    lng = serializers.FloatField()
    elevation = serializers.FloatField(required=False, allow_null=True)
    entrances = serializers.ListField(child=serializers.DictField(), required=False)


class PointSerializer(serializers.Serializer):
    lat = serializers.FloatField()
    lng = serializers.FloatField()


class RouteRequestSerializer(serializers.Serializer):
    # Start from a location id, or from a coordinate such as the phone's GPS fix.
    start_id = serializers.CharField(required=False)
    start_lat = serializers.FloatField(required=False, min_value=-90, max_value=90)
    start_lng = serializers.FloatField(required=False, min_value=-180, max_value=180)
    destination_id = serializers.CharField()
    start_entrance_id = serializers.CharField(required=False, allow_blank=True)
    destination_entrance_id = serializers.CharField(required=False, allow_blank=True)
    avoid_stairs = serializers.BooleanField(required=False, default=False)
    profile = serializers.ChoiceField(
        choices=("shortest", "gentlest"), required=False, default="shortest"
    )
    max_grade_percent = serializers.FloatField(
        required=False, allow_null=True, default=None, min_value=1.0, max_value=100.0
    )

    def validate(self, attrs):
        has_point = "start_lat" in attrs or "start_lng" in attrs
        if has_point and ("start_lat" not in attrs or "start_lng" not in attrs):
            raise serializers.ValidationError("start_lat and start_lng must be sent together.")
        if has_point == ("start_id" in attrs):
            raise serializers.ValidationError("Send either start_id or start_lat/start_lng.")
        return attrs


class RouteResponseSerializer(serializers.Serializer):
    nodeIds = serializers.ListField(child=serializers.CharField())
    points = PointSerializer(many=True)
    route_points = PointSerializer(many=True)
    usedStairs = serializers.BooleanField()
    distanceFt = serializers.FloatField()
    total_distance_m = serializers.FloatField()
    segmentDistancesFt = serializers.ListField(child=serializers.FloatField())
    elevationGainFt = serializers.FloatField()
    elevationLossFt = serializers.FloatField()
    minutes = serializers.IntegerField()
    steepness = serializers.CharField()
    profile = serializers.CharField()
    maxGradePercent = serializers.FloatField()
    steepSegments = serializers.IntegerField()
    startSnap = serializers.DictField(allow_null=True)
    directions = serializers.ListField(child=serializers.CharField())
    maneuvers = serializers.ListField(child=serializers.DictField())
    accessibility_notes = serializers.ListField(child=serializers.CharField())
