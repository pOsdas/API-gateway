from django.urls import path
from app.api.v1.companies.information.information_companies import (
    get_company_field_metadata,
    get_company_by_id,
    get_user_fields,
    get_contact_fields_metadata,
    extract_companies,
    get_full_company,
    change_company_info,
)
from app.api.v1.companies.information.information_platforms import (
    get_company_platform_list,
    get_company_platform_metadata,
    extract_platforms,
    get_full_platform_data,
    get_platforms_with_ids,
    get_platform_software,
    change_platform_software,
    change_platform_info,
)
from app.api.v1.companies.applications import (
    get_applications_fields_metadata,
    get_application_by_id,
    get_list_of_company_applications,
    get_company_application,
)
from app.api.v1.companies.pins import (
    get_pins_metadata,
    get_pin_by_id,
    get_pins_list_for_company,
    get_tab_products,
    get_tab_shipment_plan,
    get_tab_execution_by_quantity,
    get_tab_deliveries,
    pin_delivery_question,
    submit_delivery_request,
)
from app.api.v1.companies.deliveries import (
    get_deliveries_metadata,
    get_delivery_by_id_debug,
    get_deliveries_list_for_company,
    get_delivery_by_id_prod,
    change_delivery_recipient,
)
from app.api.v1.companies.catalog import (
    get_catalog_metadata,
    # get_one_product_data,
    product_catalog,
    create_pin_application_from_catalog,
    cart_registration,
    get_detailed_bull_info,
)
from app.api.v1.companies.analytics import (
    get_analytics_list_for_company, subscribe, consultation
)
from app.api.v1.companies.information.companies_groups import CompaniesGroupListView, CompaniesGroupInfoView


urlpatterns = [
    # Компании
    path('company/get-fields-metadata/', get_company_field_metadata, name='company_field_metadata'),
    path('company/get/', get_company_by_id, name='company-detail'),
    path('company/extract-batch/', extract_companies, name='extract-companies'),
    path('company/user/get-fields/', get_user_fields, name='get-user-fields_metadata'),
    path('company/get-full-company/', get_full_company, name='get_full_company'),
    path('company/contact/get-fields-metadata/', get_contact_fields_metadata, name='get-contact-metadata'),
    path('company/change-info/', change_company_info, name='change-company-info'),
    # Платформы
    path('platform/get-list/', get_company_platform_list, name='get-platform-list'),
    path('platform/get-metadata/', get_company_platform_metadata, name='get-platform-metadata'),
    path('platform/extract/', extract_platforms, name='extract-platforms'),
    path('platform/get-fields/', get_full_platform_data, name='get-full-platform-data'),
    path('platform/get-platforms-with-ids/', get_platforms_with_ids, name='get-platforms-with-ids'),
    path('platform/get-software/', get_platform_software, name='get-platform-software'),
    path('platform/edit-software/', change_platform_software, name='change-platform-software'),
    path('platform/change-info/', change_platform_info, name='change-platform-info'),
    # Заявки ЛК
    path('applications/get-fields-metadata/', get_applications_fields_metadata, name='get-fields-metadata'),
    path('applications/get-one-debug/', get_application_by_id, name='get-one-debug'),
    path('applications/get-list/', get_list_of_company_applications, name='get-applications-list'),
    path('applications/get-one-prod/', get_company_application, name='get-one-prod'),
    # Закрепления
    path('pins/get-fields-metadata/', get_pins_metadata, name='get-pins-metadata'),
    path('pins/get-one/', get_pin_by_id, name='get-pin-by-id'),
    path('pins/get-list/', get_pins_list_for_company, name='get-pins-list'),
    path('pins/get-tab-products/', get_tab_products, name='get-tab-products'),
    path('pins/get-tab-shipment/', get_tab_shipment_plan, name='get-tab-shipment'),
    path('pins/get-tab-deliveries/', get_tab_deliveries, name='get-tab-deliveries'),
    path('pins/get-tab-execution/', get_tab_execution_by_quantity, name='get-tab-execution'),
    path('pins/pin-delivery-question/', pin_delivery_question, name='pin-delivery-question'),
    path('pins/submit-delivery-request/', submit_delivery_request, name='submit-delivery-request'),
    # Доставки
    path('deliveries/get-fields-metadata/', get_deliveries_metadata, name='get-deliveries-metadata'),
    path('deliveries/get-one-debug/', get_delivery_by_id_debug, name='get-delivery-by-id-debug'),
    path('deliveries/get-list/', get_deliveries_list_for_company, name='get-deliveries-list'),
    path('deliveries/get-one-prod/', get_delivery_by_id_prod, name='get-delivery-by-id-prod'),
    path('deliveries/change-recipient/', change_delivery_recipient, name='change-delivery-recipient'),
    # Каталог
    path('catalog/get-fields-metadata/', get_catalog_metadata, name='catalog_field_metadata'),
    # path('catalog/get-one-product-debug/', get_one_product_data, name='get_product_details'),
    path('catalog/get-product-catalog/', product_catalog, name='product_catalog'),
    path('catalog/get-product-details/', get_detailed_bull_info, name='product_details'),
    path('catalog/create-pin-application/', create_pin_application_from_catalog, name='create_pin_application'),
    path('catalog/register-cart/', cart_registration, name='cart_registration'),
    # Отсчеты
    path('analytics/get-list/', get_analytics_list_for_company, name='get-analytics-list'),
    path('analytics/subscribe/', subscribe, name='analytics-subscription'),
    path('analytics/consultation/', consultation, name='analytics-consultation'),
    # Группы компаний
    path('group-info/', CompaniesGroupListView.as_view(), name='group-info'),
    path('report/', CompaniesGroupInfoView.as_view(), name='report'),
]
