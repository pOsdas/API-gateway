from typing import List
from rest_framework import serializers
from app.models import Company

from app.api.core import (
    format_revenue_details, clean_phone_number, remove_after_pipe, get_user_info
)


class CompanySerializer(serializers.ModelSerializer):
    class Meta:
        model = Company
        fields = ("id", "name")


class BitrixUserDebugSerializer(serializers.Serializer):
    ID = serializers.IntegerField()
    XML_ID = serializers.CharField(allow_blank=True)
    ACTIVE = serializers.BooleanField()
    NAME = serializers.CharField(allow_blank=True)
    LAST_NAME = serializers.CharField(allow_blank=True)
    SECOND_NAME = serializers.CharField(allow_blank=True)
    TITLE = serializers.CharField(allow_blank=True)
    EMAIL = serializers.EmailField(allow_blank=True)
    LAST_LOGIN = serializers.DateTimeField(allow_null=True)
    DATE_REGISTER = serializers.DateTimeField(allow_null=True)
    TIME_ZONE = serializers.CharField(allow_blank=True)
    IS_ONLINE = serializers.CharField(allow_blank=True)  # 'Y'/'N'
    TIMESTAMP_X = serializers.DictField(child=serializers.CharField(), allow_empty=True)
    LAST_ACTIVITY_DATE = serializers.DictField(child=serializers.CharField(), allow_empty=True)
    PERSONAL_GENDER = serializers.CharField(allow_blank=True)
    PERSONAL_PROFESSION = serializers.CharField(allow_blank=True)
    PERSONAL_WWW = serializers.CharField(allow_blank=True)
    PERSONAL_BIRTHDAY = serializers.CharField(allow_blank=True)
    PERSONAL_PHOTO = serializers.CharField(allow_blank=True, allow_null=True)
    PERSONAL_ICQ = serializers.CharField(allow_blank=True)
    PERSONAL_PHONE = serializers.CharField(allow_blank=True)
    PERSONAL_FAX = serializers.CharField(allow_blank=True)
    PERSONAL_MOBILE = serializers.CharField(allow_blank=True)
    PERSONAL_PAGER = serializers.CharField(allow_blank=True)
    PERSONAL_STREET = serializers.CharField(allow_blank=True)
    PERSONAL_CITY = serializers.CharField(allow_blank=True)
    PERSONAL_STATE = serializers.CharField(allow_blank=True)
    PERSONAL_ZIP = serializers.CharField(allow_blank=True)
    PERSONAL_COUNTRY = serializers.CharField(allow_blank=True)
    PERSONAL_MAILBOX = serializers.CharField(allow_blank=True)
    PERSONAL_NOTES = serializers.CharField(allow_blank=True)
    WORK_PHONE = serializers.CharField(allow_blank=True)
    WORK_COMPANY = serializers.CharField(allow_blank=True)
    WORK_POSITION = serializers.CharField(allow_blank=True)
    WORK_DEPARTMENT = serializers.CharField(allow_blank=True)
    WORK_WWW = serializers.CharField(allow_blank=True)
    WORK_FAX = serializers.CharField(allow_blank=True)
    WORK_PAGER = serializers.CharField(allow_blank=True)
    WORK_STREET = serializers.CharField(allow_blank=True)
    WORK_MAILBOX = serializers.CharField(allow_blank=True)
    WORK_CITY = serializers.CharField(allow_blank=True)
    WORK_STATE = serializers.CharField(allow_blank=True)
    WORK_ZIP = serializers.CharField(allow_blank=True)
    WORK_COUNTRY = serializers.CharField(allow_blank=True)
    WORK_PROFILE = serializers.CharField(allow_blank=True)
    WORK_NOTES = serializers.CharField(allow_blank=True)
    UF_EMPLOYMENT_DATE = serializers.CharField(allow_blank=True)
    UF_DEPARTMENT = serializers.ListField(child=serializers.IntegerField())
    USER_TYPE = serializers.CharField(allow_blank=True)


class CompanyContactSerializer(serializers.Serializer):
    ID = serializers.IntegerField()
    POST = serializers.CharField(allow_blank=True, allow_null=True)
    COMMENTS = serializers.CharField(allow_blank=True, allow_null=True)
    HONORIFIC = serializers.CharField(allow_blank=True, allow_null=True)
    NAME = serializers.CharField(allow_blank=True)
    SECOND_NAME = serializers.CharField(allow_blank=True)
    LAST_NAME = serializers.CharField(allow_blank=True)
    PHOTO = serializers.CharField(allow_blank=True, allow_null=True)
    LEAD_ID = serializers.CharField(allow_blank=True, allow_null=True)
    TYPE_ID = serializers.CharField(allow_blank=True)
    SOURCE_ID = serializers.CharField(allow_blank=True)
    SOURCE_DESCRIPTION = serializers.CharField(allow_blank=True, allow_null=True)
    COMPANY_ID = serializers.CharField(allow_blank=True, allow_null=True)
    BIRTHDATE = serializers.DateTimeField(allow_null=True)
    EXPORT = serializers.CharField(allow_blank=True)  # 'Y'/'N'
    HAS_PHONE = serializers.CharField(allow_blank=True)  # 'Y'/'N'
    HAS_EMAIL = serializers.CharField(allow_blank=True)  # 'Y'/'N'
    HAS_IMOL = serializers.CharField(allow_blank=True)  # 'Y'/'N'
    DATE_CREATE = serializers.DateTimeField(allow_null=True)
    DATE_MODIFY = serializers.DateTimeField(allow_null=True)
    ASSIGNED_BY_ID = serializers.CharField(allow_blank=True)
    CREATED_BY_ID = serializers.CharField(allow_blank=True)
    MODIFY_BY_ID = serializers.CharField(allow_blank=True)
    OPENED = serializers.CharField(allow_blank=True)  # 'Y'/'N'
    ORIGINATOR_ID = serializers.CharField(allow_blank=True)
    ORIGIN_ID = serializers.CharField(allow_blank=True)
    ORIGIN_VERSION = serializers.CharField(allow_blank=True, allow_null=True)
    FACE_ID = serializers.CharField(allow_blank=True, allow_null=True)
    LAST_ACTIVITY_TIME = serializers.DateTimeField(allow_null=True)
    ADDRESS = serializers.CharField(allow_blank=True, allow_null=True)
    ADDRESS_2 = serializers.CharField(allow_blank=True, allow_null=True)
    ADDRESS_CITY = serializers.CharField(allow_blank=True, allow_null=True)
    ADDRESS_POSTAL_CODE = serializers.CharField(allow_blank=True, allow_null=True)
    ADDRESS_REGION = serializers.CharField(allow_blank=True, allow_null=True)
    ADDRESS_PROVINCE = serializers.CharField(allow_blank=True, allow_null=True)
    ADDRESS_COUNTRY = serializers.CharField(allow_blank=True, allow_null=True)
    ADDRESS_LOC_ADDR_ID = serializers.CharField(allow_blank=True, allow_null=True)
    UTM_SOURCE = serializers.CharField(allow_blank=True, allow_null=True)
    UTM_MEDIUM = serializers.CharField(allow_blank=True, allow_null=True)
    UTM_CAMPAIGN = serializers.CharField(allow_blank=True, allow_null=True)
    UTM_CONTENT = serializers.CharField(allow_blank=True, allow_null=True)
    UTM_TERM = serializers.CharField(allow_blank=True, allow_null=True)
    LAST_COMMUNICATION_TIME = serializers.CharField(allow_blank=True, allow_null=True)
    LAST_ACTIVITY_BY = serializers.CharField(allow_blank=True, allow_null=True)
    UF_CRM_CONTACT_3825454787467 = serializers.CharField(allow_blank=True)
    UF_CRM_CONTACT_3825454787483 = serializers.CharField(allow_blank=True)
    UF_CRM_CONTACT_3827796492172 = serializers.CharField(allow_blank=True)
    UF_CRM_CONTACT_3827796508985 = serializers.CharField(allow_blank=True)
    UF_CRM_CONTACT_3827796518393 = serializers.CharField(allow_blank=True)
    UF_CRM_CONTACT_3827796529549 = serializers.CharField(allow_blank=True)
    UF_CRM_CONTACT_3827796537096 = serializers.CharField(allow_blank=True)
    UF_CRM_CONTACT_3827796554408 = serializers.CharField(allow_blank=True)
    UF_CRM_CONTACT_3827796561096 = serializers.CharField(allow_blank=True)
    UF_CRM_CONTACT_3827796563752 = serializers.CharField(allow_blank=True)
    UF_CRM_CONTACT_3827796579010 = serializers.CharField(allow_blank=True)
    UF_CRM_CONTACT_3827796586072 = serializers.CharField(allow_blank=True)
    UF_CRM_CONTACT_3827796589632 = serializers.CharField(allow_blank=True)
    UF_CRM_CONTACT_3841515178341 = serializers.CharField(allow_blank=True)
    UF_CRM_CONTACT_3841515178357 = serializers.CharField(allow_blank=True)
    UF_CRM_CONTACT_3841515178372 = serializers.CharField(allow_blank=True)
    UF_CRM_CONTACT_3841515178388 = serializers.CharField(allow_blank=True)
    UF_CRM_CONTACT_3841515178403 = serializers.CharField(allow_blank=True)
    UF_CRM_CONTACT_3841515193466 = serializers.CharField(allow_blank=True)
    UF_CRM_CONTACT_3841515193482 = serializers.CharField(allow_blank=True)
    UF_CRM_CONTACT_3841515193497 = serializers.CharField(allow_blank=True)
    UF_CRM_CONTACT_3841515193513 = serializers.CharField(allow_blank=True)
    UF_CRM_CONTACT_3841515280794 = serializers.CharField(allow_blank=True)
    UF_CRM_CONTACT_3841515282169 = serializers.CharField(allow_blank=True)
    UF_CRM_CONTACT_3841515802874 = serializers.CharField(allow_blank=True)
    UF_CRM_66DF0793DD82C = serializers.CharField(allow_blank=True)
    UF_CRM_ASSIGNED_BY_ID = serializers.CharField(allow_blank=True)
    UF_CRM_SERVICE_MANAGER = serializers.CharField(allow_blank=True)


class ContactValueSerializer(serializers.Serializer):
    """
    Используется BitrixCompanySerializer
    """
    ID = serializers.CharField(allow_blank=True, allow_null=True)
    VALUE_TYPE = serializers.CharField(allow_blank=True, allow_null=True)
    VALUE = serializers.CharField(allow_blank=True, allow_null=True)
    TYPE_ID = serializers.CharField(allow_blank=True, allow_null=True)


class BitrixCompanyDebugSerializer(serializers.Serializer):
    """
    Используется debug def get_full_company
    """
    ID = serializers.IntegerField()
    COMPANY_TYPE = serializers.CharField(allow_blank=True)
    TITLE = serializers.CharField(allow_blank=True)
    LEAD_ID = serializers.CharField(allow_blank=True, allow_null=True)
    HAS_PHONE = serializers.CharField(allow_blank=True)  # 'Y'/'N'
    HAS_EMAIL = serializers.CharField(allow_blank=True)  # 'Y'/'N'
    HAS_IMOL = serializers.CharField(allow_blank=True)  # 'Y'/'N'
    ASSIGNED_BY_ID = serializers.CharField(allow_null=True, allow_blank=True)
    CREATED_BY_ID = serializers.CharField(allow_null=True, allow_blank=True)
    MODIFY_BY_ID = serializers.CharField(allow_null=True, allow_blank=True)
    BANKING_DETAILS = serializers.CharField(allow_null=True, allow_blank=True)
    INDUSTRY = serializers.CharField(allow_blank=True)
    REVENUE = serializers.CharField(allow_blank=True)
    CURRENCY_ID = serializers.CharField(allow_blank=True)
    EMPLOYEES = serializers.CharField(allow_blank=True)
    COMMENTS = serializers.CharField(allow_blank=True)
    DATE_CREATE = serializers.DateTimeField(allow_null=True)
    DATE_MODIFY = serializers.DateTimeField(allow_null=True)
    OPENED = serializers.CharField(allow_blank=True)  # 'Y'/'N'
    IS_MY_COMPANY = serializers.CharField(allow_blank=True)  # 'Y'/'N'
    ORIGINATOR_ID = serializers.CharField(allow_null=True, allow_blank=True)
    ORIGIN_ID = serializers.CharField(allow_null=True, allow_blank=True)
    ORIGIN_VERSION = serializers.CharField(allow_null=True, allow_blank=True)
    LAST_ACTIVITY_TIME = serializers.DateTimeField(allow_null=True)
    ADDRESS = serializers.CharField(allow_null=True, allow_blank=True)
    ADDRESS_2 = serializers.CharField(allow_null=True, allow_blank=True)
    ADDRESS_CITY = serializers.CharField(allow_null=True, allow_blank=True)
    ADDRESS_POSTAL_CODE = serializers.CharField(allow_null=True, allow_blank=True)
    ADDRESS_REGION = serializers.CharField(allow_null=True, allow_blank=True)
    ADDRESS_PROVINCE = serializers.CharField(allow_null=True, allow_blank=True)
    ADDRESS_COUNTRY = serializers.CharField(allow_null=True, allow_blank=True)
    ADDRESS_COUNTRY_CODE = serializers.CharField(allow_null=True, allow_blank=True)
    ADDRESS_LOC_ADDR_ID = serializers.CharField(allow_null=True, allow_blank=True)
    ADDRESS_LEGAL = serializers.CharField(allow_null=True, allow_blank=True)
    REG_ADDRESS = serializers.CharField(allow_null=True, allow_blank=True)
    REG_ADDRESS_2 = serializers.CharField(allow_null=True, allow_blank=True)
    REG_ADDRESS_CITY = serializers.CharField(allow_null=True, allow_blank=True)
    REG_ADDRESS_POSTAL_CODE = serializers.CharField(allow_null=True, allow_blank=True)
    REG_ADDRESS_REGION = serializers.CharField(allow_null=True, allow_blank=True)
    REG_ADDRESS_PROVINCE = serializers.CharField(allow_null=True, allow_blank=True)
    REG_ADDRESS_COUNTRY = serializers.CharField(allow_null=True, allow_blank=True)
    REG_ADDRESS_COUNTRY_CODE = serializers.CharField(allow_null=True, allow_blank=True)
    REG_ADDRESS_LOC_ADDR_ID = serializers.CharField(allow_null=True, allow_blank=True)
    UTM_SOURCE = serializers.CharField(allow_null=True, allow_blank=True)
    UTM_MEDIUM = serializers.CharField(allow_null=True, allow_blank=True)
    UTM_CAMPAIGN = serializers.CharField(allow_null=True, allow_blank=True)
    UTM_CONTENT = serializers.CharField(allow_null=True, allow_blank=True)
    UTM_TERM = serializers.CharField(allow_null=True, allow_blank=True)
    PARENT_ID_135 = serializers.CharField(allow_null=True, allow_blank=True)
    PARENT_ID_147 = serializers.CharField(allow_null=True, allow_blank=True)
    PARENT_ID_178 = serializers.CharField(allow_null=True, allow_blank=True)
    LAST_ACTIVITY_BY = serializers.CharField(allow_null=True, allow_blank=True)
    LAST_COMMUNICATION_TIME = serializers.CharField(allow_null=True, allow_blank=True)
    UF_CRM_1704989706 = serializers.CharField(allow_null=True, allow_blank=True)
    UF_CRM_COMPANY_3827796507782 = serializers.CharField(allow_null=True, allow_blank=True)
    UF_CRM_COMPANY_3827796517346 = serializers.CharField(allow_null=True, allow_blank=True)
    UF_CRM_COMPANY_3827796528487 = serializers.CharField(allow_null=True, allow_blank=True)
    UF_CRM_COMPANY_3827796535940 = serializers.CharField(allow_null=True, allow_blank=True)
    UF_CRM_COMPANY_3827796553346 = serializers.CharField(allow_null=True, allow_blank=True)
    UF_CRM_COMPANY_3827796560080 = serializers.CharField(allow_null=True, allow_blank=True)
    UF_CRM_COMPANY_3827796562987 = serializers.CharField(allow_null=True, allow_blank=True)
    UF_CRM_COMPANY_3827796578056 = serializers.CharField(allow_null=True, allow_blank=True)
    UF_CRM_COMPANY_3827796585010 = serializers.CharField(allow_null=True, allow_blank=True)
    UF_CRM_COMPANY_3827796588694 = serializers.CharField(allow_null=True, allow_blank=True)
    UF_CRM_1712765168 = serializers.ListField(child=serializers.CharField())
    UF_SEED_CONSUMPTION_YEAR = serializers.CharField(allow_null=True, allow_blank=True)
    UF_NOTIFICATIONS_CONSUMPTION_RATE = serializers.CharField(allow_null=True, allow_blank=True),
    UF_LAST_DEAL_ALTA = serializers.CharField(allow_null=True, allow_blank=True)
    UF_LAST_DEAL_ALTA_DOSE = serializers.CharField(allow_null=True, allow_blank=True)
    UF_LAST_DEAL_ALTA_DATE = serializers.DateTimeField(allow_null=True)
    UF_NEXT_ORDER_DATE = serializers.DateTimeField(allow_null=True)
    UF_OVERDUE_DEBT_PREGNANCY_SERVICE = serializers.CharField(allow_blank=True)
    UF_OVERDUE_DEBT_SERVICE = serializers.CharField(allow_blank=True)
    UF_INN = serializers.CharField(allow_blank=True)
    UF_NUMBER_TRIBAL_REGISTER = serializers.CharField(allow_blank=True)
    UF_REGISTRANTNUMBER_TRIBAL_REGISTER = serializers.CharField(allow_blank=True)
    UF_REGION_TRIBAL_REGISTER = serializers.CharField(allow_blank=True)
    UF_SECTOR_TRIBAL_REGISTER = serializers.CharField(allow_blank=True)
    UF_ORGANIZATION_TYPE_TRIBAL_REGISTER = serializers.CharField(allow_blank=True)
    UF_ANIMAL_TYPE_TRIBAL_REGISTER = serializers.CharField(allow_blank=True)
    UF_BREED_TRIBAL_REGISTER = serializers.CharField(allow_blank=True)
    UF_ADDRESS_TRIBAL_REGISTER = serializers.CharField(allow_blank=True)
    UF_CRM_1734695171 = serializers.CharField(allow_blank=True)
    UF_PLEMREGISTER_UPDATE = serializers.DateTimeField(allow_null=True)
    UF_CRM_COMPANY_AGR_COMMENT = serializers.CharField(allow_blank=True)
    UF_CRM_COMPANY_AGR_AGROHOLDING = serializers.CharField(allow_blank=True)
    UF_CRM_COMPANY_AGR_GROUP_COMPANY = serializers.CharField(allow_blank=True)
    UF_CRM_COMPANY_AGR_LPR = serializers.BooleanField()
    UF_CRM_COMPANY_AGR_ACTIVITY_TYPE = serializers.BooleanField()
    UF_CRM_COMPANY_AGR_REGION = serializers.BooleanField()
    UF_CRM_COMPANY_AGR_A_CLIENT = serializers.ListField(child=serializers.CharField())
    UF_CRM_COMPANY_AGR_B_CLIENT = serializers.BooleanField()
    UF_CRM_COMPANY_AGR_C_CLIENT = serializers.BooleanField()
    UF_CRM_COMPANY_AGR_TOTAL_HEADS_ALL_KINDS = serializers.CharField(allow_blank=True)
    UF_CRM_COMPANY_AGR_TOTAL_HEADS_ALL_KINDS_DETAILS = serializers.BooleanField()
    UF_CRM_COMPANY_AGR_KRS_BULL = serializers.CharField(allow_blank=True)
    UF_CRM_COMPANY_AGR_DAIRY_COWS = serializers.CharField(allow_blank=True)
    UF_CRM_COMPANY_AGR_HEIFER = serializers.CharField(allow_blank=True)
    UF_CRM_COMPANY_AGR_FARMLAND_AREA = serializers.CharField(allow_blank=True)
    UF_CRM_COMPANY_AGR_DATE_CONFIRMATION = serializers.CharField(allow_blank=True)
    UF_CRM_COMPANY_AGR_ANIMAL_TYPE = serializers.CharField(allow_blank=True)
    UF_CRM_COMPANY_AGR_ID_VETIS_MERCURY = serializers.CharField(allow_blank=True)
    UF_CRM_COMPANY_AGR_INFORMATION_SYSTEMS = serializers.BooleanField()
    UF_CRM_COMPANY_AGR_ID_DAIRY_COMP = serializers.CharField(allow_blank=True)
    UF_CRM_COMPANY_AGR_COMMENT_AGR = serializers.CharField(allow_blank=True)
    UF_CRM_COMPANY_AGR_CHANGED = serializers.CharField(allow_blank=True)
    UF_CRM_COMPANY_AGR_CHANGES_STORY = serializers.BooleanField()
    UF_CRM_COMPANY_AGR_DATE_MATCHED = serializers.CharField(allow_blank=True)
    UF_CRM_COMPANY_AGR_MATCHED_BY = serializers.CharField(allow_blank=True)
    UF_CRM_LIVESTOCK_TOTAL = serializers.CharField(allow_blank=True)
    UF_CRM_LIVESTOCK_MILKCOW = serializers.CharField(allow_blank=True)
    UF_CRM_LIVESTOCK_HEIFER = serializers.CharField(allow_blank=True)
    UF_CRM_LIVESTOCK_COMMENT = serializers.CharField(allow_blank=True)
    UF_CRM_LIVESTOCK_UPDATE_DATE = serializers.DateTimeField(allow_null=True)
    UF_CRM_6822C62F64AC6 = serializers.CharField(allow_blank=True)
    UF_CRM_682DCBFE04652 = serializers.CharField(allow_blank=True)
    UF_CRM_COMPANY_3841515162716 = serializers.CharField(allow_blank=True)
    UF_CRM_COMPANY_3841515162732 = serializers.CharField(allow_blank=True)
    UF_CRM_COMPANY_3841515162747 = serializers.CharField(allow_blank=True)
    UF_CRM_COMPANY_3841515192982 = serializers.CharField(allow_blank=True)
    UF_CRM_COMPANY_3841515162763 = serializers.CharField(allow_blank=True)
    UF_CRM_COMPANY_3841515192997 = serializers.CharField(allow_blank=True)
    UF_CRM_COMPANY_3841515162778 = serializers.CharField(allow_blank=True)
    UF_CRM_COMPANY_3841515280357 = serializers.CharField(allow_blank=True)
    UF_CRM_COMPANY_3841515193013 = serializers.CharField(allow_blank=True)
    UF_CRM_COMPANY_3841515162794 = serializers.CharField(allow_blank=True)
    UF_CRM_COMPANY_3841515281888 = serializers.CharField(allow_blank=True)
    UF_CRM_COMPANY_3841515162810 = serializers.CharField(allow_blank=True)
    UF_CRM_1705073550 = serializers.CharField(allow_blank=True)
    UF_CRM_1705073589 = serializers.CharField(allow_blank=True)
    UF_CRM_1706716406 = serializers.CharField(allow_blank=True)
    UF_CRM_1706717210 = serializers.CharField(allow_blank=True)
    UF_CRM_1706774498 = serializers.CharField(allow_blank=True)
    UF_CRM_1706776140 = serializers.CharField(allow_blank=True)
    UF_CRM_1706776164 = serializers.CharField(allow_blank=True)
    UF_CRM_1706776550 = serializers.DateTimeField(allow_null=True)
    UF_CRM_1706787098195 = serializers.CharField(allow_blank=True)
    UF_CRM_1706787120469 = serializers.CharField(allow_blank=True)
    UF_CRM_1705667549 = serializers.CharField(allow_blank=True)
    UF_CRM_1706716090505 = serializers.CharField(allow_blank=True)
    UF_CRM_1711632223 = serializers.CharField(allow_blank=True)
    UF_CRM_1711633243 = serializers.CharField(allow_blank=True)
    UF_CRM_1705935250 = serializers.CharField(allow_blank=True)
    UF_CRM_1706860720 = serializers.CharField(allow_blank=True)
    UF_CRM_REGION_ALTA_TEXT = serializers.CharField(allow_blank=True)
    UF_CRM_DISCOUNT_PAST_YEAR = serializers.CharField(allow_blank=True)
    UF_CRM_DISCOUNT_CURRENT_YEAR = serializers.CharField(allow_blank=True)
    UF_CRM_1711712522 = serializers.ListField(child=serializers.CharField())
    UF_CRM_DEBUG = serializers.CharField(allow_blank=True)
    UF_CRM_COMPANY_3827796491204 = serializers.CharField(allow_blank=True)
    UF_CRM_1706784254 = serializers.CharField(allow_blank=True)
    UF_CRM_COMPANY_3825454787014 = serializers.CharField(allow_blank=True)
    PHONE = ContactValueSerializer(many=True, required=False)
    EMAIL = ContactValueSerializer(many=True, required=False)


# Вложенные сериализаторы для CompanyDataSerializer
class LivestockSerializer(serializers.Serializer):
    total = serializers.IntegerField(source="UF_CRM_LIVESTOCK_TOTAL", default=0)
    milk_cows = serializers.IntegerField(source="UF_CRM_LIVESTOCK_MILKCOW", default=0)
    heifers = serializers.IntegerField(source="UF_CRM_LIVESTOCK_HEIFER", default=0)
    update_date = serializers.DateTimeField(source="UF_CRM_LIVESTOCK_UPDATE_DATE", allow_null=True, required=False)

    def to_representation(self, instance):
        if not isinstance(instance, dict):
            return super().to_representation(isinstance)

        def to_int(v):
            try:
                return int(v) if v is not None and v != "" else None
            except Exception:
                return None

        rep = {
            "total": to_int(instance.get("UF_CRM_LIVESTOCK_TOTAL")),
            "milk_cows": to_int(instance.get("UF_CRM_LIVESTOCK_MILKCOW")),
            "heifers": to_int(instance.get("UF_CRM_LIVESTOCK_HEIFER")),
            "update_date": instance.get("UF_CRM_LIVESTOCK_UPDATE_DATE"),
        }
        return rep


class DirectorSerializer(serializers.Serializer):
    fullname = serializers.SerializerMethodField()
    post = serializers.CharField(source="POST", allow_null=True, required=False)
    phone = serializers.SerializerMethodField()
    email = serializers.SerializerMethodField()

    # noinspection PyMethodMayBeStatic
    def get_fullname(self, obj) -> str:
        if isinstance(obj, dict):
            return " ".join(filter(
                None, [obj.get("LAST_NAME", ""), obj.get("NAME", ""), obj.get("SECOND_NAME", "")]
            )).strip()
        return str(obj)  # если вдруг пришла строка

    # noinspection PyMethodMayBeStatic
    def get_phone(self, obj) -> List[str]:
        phones = []
        if not isinstance(obj, dict):
            return phones
        for p in obj.get("PHONE", []) or []:
            if isinstance(p, dict):
                val = p.get("VALUE")
                cleaned = clean_phone_number(val)
                if cleaned:
                    phones.append(cleaned)
            else:
                cleaned = clean_phone_number(p)
                if cleaned:
                    phones.append(cleaned)
        return phones

    # noinspection PyMethodMayBeStatic
    def get_email(self, obj) -> List[str]:
        emails = []
        if not isinstance(obj, dict):
            return emails
        for e in obj.get("EMAIL", []) or []:
            if isinstance(e, dict):
                val = e.get("VALUE")
                if val:
                    emails.append(val)
            else:
                emails.append(str(e))
        return emails


class ContactsSerializer(serializers.Serializer):
    directors = DirectorSerializer(many=True, required=False, default=list)
    phone = serializers.SerializerMethodField()
    email = serializers.SerializerMethodField()

    # noinspection PyMethodMayBeStatic
    def get_phone(self, obj) -> List[str]:
        out = []
        for p in obj.get("PHONE", []) or []:
            if isinstance(p, dict):
                v = p.get("VALUE")
                cleaned = clean_phone_number(v)
                if cleaned:
                    out.append(cleaned)
            else:
                cleaned = clean_phone_number(p)
                if cleaned:
                    out.append(cleaned)
        return out

    # noinspection PyMethodMayBeStatic
    def get_email(self, obj) -> List[str]:
        out = []
        for e in obj.get("EMAIL", []) or []:
            if isinstance(e, dict):
                v = e.get("VALUE")
                if v:
                    out.append(v)
            else:
                out.append(str(e))
        return out


class RequisitesSerializer(serializers.Serializer):
    fact_address = serializers.CharField(source="ADDRESS", allow_null=True, required=False)
    legal_address = serializers.CharField(source="UF_ADDRESS_TRIBAL_REGISTER", allow_null=True, required=False)
    business_region = serializers.SerializerMethodField()

    # noinspection PyMethodMayBeStatic
    def get_business_region(self, obj):
        industry_parts = str(obj.get("INDUSTRY")).split()
        if len(industry_parts) >= 4:
            return f"{industry_parts[-2]} {industry_parts[-1]}"
        return None


class ManagerSerializer(serializers.Serializer):
    responsible_id = serializers.IntegerField(source="ASSIGNED_BY_ID", allow_null=True)
    responsible_full_name = serializers.SerializerMethodField()
    responsible_phone = serializers.SerializerMethodField()
    responsible_email = serializers.SerializerMethodField()
    responsible_photo = serializers.SerializerMethodField()

    def __init__(self, *args, include_photo=True, **kwargs):
        super().__init__(*args, **kwargs)
        if not include_photo:
            self.fields.pop("responsible_photo")

    def _responsible_lookup(self, obj):
        if not hasattr(self, "_responsible_cache"):
            self._responsible_cache = {}
        responsible_id = obj.get("ASSIGNED_BY_ID") if isinstance(obj, dict) else None
        if not responsible_id:
            return None
        if responsible_id not in self._responsible_cache:
            self._responsible_cache[responsible_id] = get_user_info(responsible_id)
        return self._responsible_cache.get(responsible_id)

    # noinspection PyMethodMayBeStatic
    def get_responsible_full_name(self, obj):
        data = self._responsible_lookup(obj)
        return data.get("full_name") if data else None

    # noinspection PyMethodMayBeStatic
    def get_responsible_phone(self, obj):
        data = self._responsible_lookup(obj)
        if not data:
            return None
        phones = data.get("phone") or data.get("phones") or []
        normalized = []
        if isinstance(phones, list):
            for p in phones:
                normalized_phone = clean_phone_number(p)
                if normalized_phone:
                    normalized.append(normalized_phone)
        elif isinstance(phones, str):
            cleaned = clean_phone_number(phones)
            if cleaned:
                normalized = [cleaned]
        return normalized or None

    # noinspection PyMethodMayBeStatic
    def get_responsible_email(self, obj):
        data = self._responsible_lookup(obj)
        if not data:
            return None
        emails = data.get("email") or data.get("emails")
        if isinstance(emails, list):
            return emails
        if isinstance(emails, str):
            return [emails]
        return None

    def get_responsible_photo(self, obj):
        data = self._responsible_lookup(obj)
        return data.get("photo") if data else None


class ServiceManagerSerializer(serializers.Serializer):
    responsible_id = serializers.IntegerField(source="UF_CRM_17404989706", allow_null=True)
    responsible_full_name = serializers.SerializerMethodField()
    responsible_phone = serializers.SerializerMethodField()
    responsible_email = serializers.SerializerMethodField()
    responsible_photo = serializers.SerializerMethodField()

    def __init__(self, *args, include_photo=True, **kwargs):
        super().__init__(*args, **kwargs)
        if not include_photo:
            self.fields.pop("responsible_photo")

    def _responsible_lookup(self, obj):
        if not hasattr(self, "_responsible_cache"):
            self._responsible_cache = {}
        responsible_id = obj.get("UF_CRM_17404989706") if isinstance(obj, dict) else None
        if not responsible_id:
            return None
        if responsible_id not in self._responsible_cache:
            self._responsible_cache[responsible_id] = get_user_info(responsible_id)
        return self._responsible_cache.get(responsible_id)

    # noinspection PyMethodMayBeStatic
    def get_responsible_full_name(self, obj):
        data = self._responsible_lookup(obj)
        return data.get("full_name") if data else None

    # noinspection PyMethodMayBeStatic
    def get_responsible_phone(self, obj):
        data = self._responsible_lookup(obj)
        if not data:
            return None
        phones = data.get("phone") or data.get("phones") or []
        normalized = []
        if isinstance(phones, list):
            for p in phones:
                normalized_phone = clean_phone_number(p)
                if normalized_phone:
                    normalized.append(normalized_phone)
        elif isinstance(phones, str):
            cleaned = clean_phone_number(phones)
            if cleaned:
                normalized = [cleaned]
        return normalized or None

    # noinspection PyMethodMayBeStatic
    def get_responsible_email(self, obj):
        data = self._responsible_lookup(obj)
        if not data:
            return None
        emails = data.get("email") or data.get("emails")
        if isinstance(emails, list):
            return emails
        if isinstance(emails, str):
            return [emails]
        return None

    def get_responsible_photo(self, obj):
        data = self._responsible_lookup(obj)
        return data.get("photo") if data else None


class CompanyDataSerializer(serializers.Serializer):
    """
    Обработчик для компании/компаний
    """
    id = serializers.IntegerField(source="ID")
    name = serializers.CharField(source="TITLE")
    debt = serializers.SerializerMethodField()
    revenue = serializers.FloatField(source="REVENUE", default=0.0)
    currency = serializers.CharField(source="CURRENCY_ID")
    revenue_details = serializers.SerializerMethodField()

    livestock = LivestockSerializer(source="*", required=False)
    contacts = ContactsSerializer(source="*", required=False)
    requisites = RequisitesSerializer(source="*", required=False)
    manager = ManagerSerializer(source="*", required=False, include_photo=False)
    service_managers = ServiceManagerSerializer(source="*", required=False, include_photo=False)

    # noinspection PyMethodMayBeStatic
    def get_debt(self, obj):
        raw = obj.get("UF_OVERDUE_DEBT_SERVICE")
        if raw:
            return remove_after_pipe(raw)
        return None

    # noinspection PyMethodMayBeStatic
    def get_revenue_details(self, obj):
        raw = obj.get("UF_CRM_141705667549")
        if raw:
            return format_revenue_details(raw)
        return None

    def to_representation(self, instance):
        rep = super().to_representation(instance)

        directors = self.context.get("directors", [])
        if directors and isinstance(directors, dict):
            directors = [directors]

        rep_contacts = rep.get("contacts", {})
        rep_contacts["directors"] = DirectorSerializer(directors, many=True).data
        rep["contacts"] = rep_contacts

        return rep


class ChangeCompanyInfoSerializer(serializers.Serializer):
    user_fullname = serializers.CharField(required=True)
    company_name = serializers.CharField(required=True)
    comment = serializers.CharField(required=True)
