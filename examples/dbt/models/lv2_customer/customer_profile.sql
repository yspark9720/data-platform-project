{{ config(
    materialized='table',
    post_hook=[
        "ALTER TABLE {{ this }} DROP CONSTRAINT IF EXISTS pk_{{ this.table }} CASCADE",
        "ALTER TABLE {{ this }} ADD CONSTRAINT pk_{{ this.table }} PRIMARY KEY (customer_id)"
    ]
) }}

with unified_contacts as (
    select
        customer_id,
        cleanse_contact(customer_name, 'name') as customer_name,
        cleanse_contact(phone, 'phone') as phone,
        cleanse_contact(email, 'email') as email,
        'crm' as source_system
    from {{ source('lv1_crm', 'customer_contact') }}
    where customer_id is not null

    union all

    select
        customer_id,
        cleanse_contact(buyer_name, 'name') as customer_name,
        cleanse_contact(buyer_phone, 'phone') as phone,
        null as email,
        'orders' as source_system
    from {{ source('lv1_orders', 'payment_history') }}
    where customer_id is not null

    union all

    select
        customer_id,
        cleanse_contact(member_name, 'name') as customer_name,
        cleanse_contact(mobile_phone, 'phone') as phone,
        cleanse_contact(member_email, 'email') as email,
        'web' as source_system
    from {{ source('lv1_web', 'member_base') }}
    where customer_id is not null
),

ranked_contacts as (
    select
        *,
        row_number() over (
            partition by customer_id
            order by
                case source_system
                    when 'crm' then 1
                    when 'orders' then 2
                    else 3
                end,
                customer_name nulls last,
                phone nulls last
        ) as rn
    from unified_contacts
),

latest_marketing_consent as (
    select
        customer_id,
        max(consent_updated_at) filter (where channel = 'SMS') as sms_consent_at,
        bool_or(consent_yn = 'Y') filter (where channel = 'SMS') as sms_consent,
        max(consent_updated_at) filter (where channel = 'TEL') as tel_consent_at,
        bool_or(consent_yn = 'Y') filter (where channel = 'TEL') as tel_consent
    from {{ source('lv1_marketing', 'marketing_consent') }}
    group by customer_id
)

select
    c.customer_id,
    c.customer_name,
    c.phone,
    c.email,
    c.source_system as primary_source_system,
    coalesce(m.sms_consent, false) as sms_consent,
    m.sms_consent_at,
    coalesce(m.tel_consent, false) as tel_consent,
    m.tel_consent_at,
    current_timestamp as mart_updated_at
from ranked_contacts c
left join latest_marketing_consent m
    on c.customer_id = m.customer_id
where c.rn = 1
