from rest_framework import serializers
from urllib.parse import urljoin
import os
from dotenv import load_dotenv

from app.api.core import get_company_bitrix_id

load_dotenv(encoding="utf-8")
CATALOG_BASE_URL = os.getenv("CATALOG_BASE_URL")


# Вложенные сериализаторы
class SeedSerializer(serializers.Serializer):
    """Семя"""
    id = serializers.IntegerField()
    name = serializers.CharField(allow_blank=False)
    count = serializers.IntegerField(allow_null=False)
    article = serializers.CharField(allow_blank=False)


class ServicesSerializer(serializers.Serializer):
    """Услуги"""
    id = serializers.IntegerField()
    name = serializers.CharField(allow_blank=False)


class GoodsSerializer(serializers.Serializer):
    """Товары"""
    id = serializers.IntegerField()
    name = serializers.CharField(allow_blank=False)
    count = serializers.IntegerField(allow_null=False)


class ItSolutionsSerializer(serializers.Serializer):
    """it-решения"""
    id = serializers.IntegerField()
    name = serializers.CharField(allow_blank=False)


class EducationSerializer(serializers.Serializer):
    """Обучение"""
    id = serializers.IntegerField()
    name = serializers.CharField(allow_blank=False)


class CartSerializer(serializers.Serializer):
    seeds = SeedSerializer(required=False, many=True)
    services = ServicesSerializer(required=False, many=True)
    it_solutions = ItSolutionsSerializer(required=False, many=True)
    education = EducationSerializer(required=False, many=True)
    goods = GoodsSerializer(required=False, many=True)

    company_id = serializers.IntegerField(write_only=True, required=True)
    bitrix_id = serializers.SerializerMethodField(read_only=True)
    user_fullname = serializers.CharField()
    company_name = serializers.CharField()
    # frontend отправляет comment
    comment = serializers.CharField(write_only=True, required=False, allow_blank=True)

    # вернем клиенту - комбинированный комментарий
    combined_comment = serializers.SerializerMethodField(read_only=True)

    def validate(self, attrs):
        if not any(attrs.get(field) for field in ["seeds", "services", "it_solutions", "education", "goods"]):
            raise serializers.ValidationError({
                "cart": "Нужно добавить хотя бы что-то в корзину",
            })
        return attrs

    def get_bitrix_id(self, obj):
        return get_company_bitrix_id(obj.get("company_id"))

    def get_combined_comment(self, obj):
        try:
            real_comment = obj.get("comment", "") or ""
        except Exception:
            real_comment = ""

        """Все товары кроме семени"""
        parts = []
        # услуги
        services = obj.get("services", [])
        for service in services:
            parts.append(service["name"])

        # it-решения
        its = obj.get("it_solutions", [])
        for it in its:
            parts.append(it["name"])

        # обучение
        education = obj.get("education", [])
        for edu in education:
            parts.append(edu["name"])

        # товары
        goods = obj.get("goods", [])
        for good in goods:
            parts.append(f"{good['name']} {good['count']}")

        return f"Товары: {", ".join(parts)}; \n Комментарий: {real_comment}"


class ProductCatalogParamsSerializer(serializers.Serializer):
    section = serializers.ChoiceField(
        choices=[
            ("seed", "семя"), ("services", "услуги"), ("goods", "товары"),
            ("education", "обучение"), ("it-solutions", "it-решения")
        ],
        required=True,
        help_text="Товары из какого раздела вы хотите получить",
    )
    refresh = serializers.BooleanField(default=False, required=False)


class BullDetailedDataSerializer(serializers.Serializer):
    bull_id = serializers.IntegerField()
    name = serializers.CharField(source="Name")
    article = serializers.CharField(source="NAABCode")
    full_name = serializers.CharField(source="FullName")
    image = serializers.SerializerMethodField()
    pedigree = serializers.CharField(source="Pedigree", allow_null=True)
    inter_reg_number = serializers.CharField(source="InterRegNumber", allow_null=True)
    birth_date = serializers.CharField(source="DOB", allow_null=True)
    kappa_casein = serializers.CharField(source="KappaCasein", allow_null=True)
    beta_casein = serializers.CharField(source="BetaCasein", allow_null=True)
    hallo_types = serializers.SerializerMethodField()
    genetic_codes = serializers.SerializerMethodField()
    aaa = serializers.CharField(source="aAa", allow_null=True)
    dms = serializers.CharField(source="DMS", allow_null=True)
    efi = serializers.CharField(source="EFI", allow_null=True)
    rha = serializers.CharField(source="RHA", allow_null=True)
    proof = serializers.SerializerMethodField()
    data_source = serializers.CharField(source="DataSource", allow_null=True)
    bull_storage_link = serializers.SerializerMethodField()
    tpi = serializers.CharField(source="IDX", allow_null=True)
    nms = serializers.CharField(source="NM", allow_null=True)

    def get_image(self, obj):
        image_path = obj.get("ImageURL")
        if image_path:
            return urljoin(CATALOG_BASE_URL.replace("/api/", ""), image_path.lstrip("/"))
        return ""

    def get_proof(self, obj):
        proofs = obj.get("Proofs", {})
        for item in proofs.values():
            proof = item.get("Proof", None)
            if proof is not None:
                return proof
        return None

    def _make_list(self, attr) -> list:
        return attr.split() if attr else []

    def get_hallo_types(self, obj) -> list:
        hallo_types = obj.get("Haplotypes")
        data_list = self._make_list(hallo_types)
        return data_list

    def get_genetic_codes(self, obj) -> list:
        genetic_codes = obj.get("GeneticCodes")
        data_list = self._make_list(genetic_codes)
        return data_list

    def get_bull_storage_link(self, obj) -> str:
        naab = obj.get("NAABCode")
        bull_storage_link = f"https://bullsearch.altagenetics.com/english/BS/Bull/{naab}"
        return bull_storage_link


