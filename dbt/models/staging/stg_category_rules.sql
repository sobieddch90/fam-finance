SELECT
        TRIM(rule_id) AS rule_id,
        priority,
        TRIM(action) AS action,
        TRIM(match_type) AS match_type,
        date_from,
        date_to,
        TRIM(description_pattern) AS pattern,
        amount_min,
        amount_max,
        TRIM(category) AS category,
        TRIM(normalized_description) AS normalized_description,
        TRIM(member) AS family_member,
        account,
        source,
        TRIM(notes) AS notes

FROM
        {{ source('raw', 'category_rules') }}