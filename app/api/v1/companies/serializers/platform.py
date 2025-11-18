from rest_framework import serializers

from app.models import Company


class CompanyPlatformsListSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    title = serializers.CharField(allow_blank=True)
    contactId = serializers.IntegerField()
    ufCrm6Livestock = serializers.CharField(allow_blank=True)
    ufCrm6CountCow = serializers.CharField(allow_null=True)
    ufCrm6CountHeifer = serializers.CharField(allow_null=True)
    ufCrm6MainBreed = serializers.CharField(allow_blank=True, allow_null=True)
    ufCrm6Adres = serializers.CharField(allow_blank=True, allow_null=True)
    ufCrm6Workhours = serializers.CharField(allow_blank=True, allow_null=True)
    lastActivityTime = serializers.DateTimeField(allow_null=True)


class FullPlatformDataSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    xmlId = serializers.CharField(allow_blank=True)
    title = serializers.CharField(allow_blank=True)
    createdBy = serializers.IntegerField()
    updatedBy = serializers.IntegerField()
    movedBy = serializers.IntegerField()
    createdTime = serializers.DateTimeField()
    updatedTime = serializers.DateTimeField()
    movedTime = serializers.DateTimeField()
    categoryId = serializers.IntegerField()
    opened = serializers.CharField()
    previousStageId = serializers.CharField(allow_blank=True)
    begindate = serializers.DateTimeField()
    closedate = serializers.DateTimeField()
    companyId = serializers.IntegerField()
    contactId = serializers.IntegerField()
    opportunity = serializers.FloatField()
    isManualOpportunity = serializers.CharField()
    taxValue = serializers.FloatField()
    currencyId = serializers.CharField()
    opportunityAccount = serializers.FloatField()
    taxValueAccount = serializers.FloatField()
    accountCurrencyId = serializers.CharField()
    mycompanyId = serializers.IntegerField()
    sourceId = serializers.CharField()
    sourceDescription = serializers.CharField(allow_blank=True)
    webformId = serializers.IntegerField()
    ufCrm6ContactName = serializers.CharField(allow_blank=True)
    ufCrm6Livestock = serializers.CharField(allow_blank=True)
    ufCrm6Longitude = serializers.CharField(allow_blank=True)
    ufCrm6Latitude = serializers.CharField(allow_blank=True)
    ufCrm6CountCow = serializers.CharField(allow_blank=True)
    ufCrm6CountHeifer = serializers.CharField(allow_blank=True)
    ufCrm6Comment = serializers.CharField(allow_blank=True)
    ufCrm6DairyComp = serializers.CharField(allow_blank=True)
    ufCrm6Selex = serializers.CharField(allow_blank=True)
    ufCrm6State = serializers.CharField(allow_blank=True)
    ufCrm6MainBreed = serializers.CharField(allow_blank=True)
    ufCrm6Packaging = serializers.CharField(allow_blank=True)
    ufCrm6Adres = serializers.CharField(allow_null=True, allow_blank=True)
    ufCrm6_1700562486036 = serializers.CharField(allow_null=True, allow_blank=True)
    ufCrm6Workhours = serializers.CharField(allow_blank=True)
    assignedById = serializers.IntegerField()
    lastActivityBy = serializers.IntegerField()
    lastActivityTime = serializers.DateTimeField()
    lastCommunicationTime = serializers.DateTimeField(allow_null=True)
    lastCommunicationCallTime = serializers.DateTimeField(allow_null=True)
    lastCommunicationEmailTime = serializers.DateTimeField(allow_null=True)
    lastCommunicationImolTime = serializers.DateTimeField(allow_null=True)
    lastCommunicationWebformTime = serializers.DateTimeField(allow_null=True)
    utmSource = serializers.CharField(allow_null=True, allow_blank=True)
    utmMedium = serializers.CharField(allow_null=True, allow_blank=True)
    utmCampaign = serializers.CharField(allow_null=True, allow_blank=True)
    utmContent = serializers.CharField(allow_null=True, allow_blank=True)
    utmTerm = serializers.CharField(allow_null=True, allow_blank=True)
    observers = serializers.ListField(child=serializers.IntegerField(), allow_empty=True)
    contactIds = serializers.ListField(child=serializers.IntegerField(), allow_empty=True)
    entityTypeId = serializers.IntegerField()


class PlatformsWithIdsSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.CharField(source="title")


class CompanySystemsSerializer(serializers.Serializer):
    systems = serializers.ListField(
        child=serializers.ChoiceField(choices=Company.SYSTEMS_CHOICES),
    )
    selex = serializers.BooleanField(default=False)

    def validate(self, attrs):
        has_selex = "selex" in attrs
        has_systems = bool(attrs.get("systems"))

        if not has_systems and not has_selex:
            raise serializers.ValidationError(
                "Нужно указать хотя бы одно поле: либо selex, либо systems",
            )
        return attrs


class ChangeCompanyPlatformInfoSerializer(serializers.Serializer):
    user_fullname = serializers.CharField(required=True)
    company_name = serializers.CharField(required=True)
    comment = serializers.CharField(required=True)
