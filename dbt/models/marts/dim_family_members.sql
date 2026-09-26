SELECT
        member_id,
        member_name,
        member_type,
        notes,
        active
FROM
        {{ ref('stg_family_members') }}