SELECT
        member_id,
        TRIM(member_name) AS member_name,
        TRIM(member_type) AS member_type,
        active,
        TRIM(notes) AS notes

FROM
        {{ source('raw', 'family_members') }}