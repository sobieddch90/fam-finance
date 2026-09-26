SELECT
        TRIM(rule_id) AS rule_id,
        priority,
        TRIM(action) AS action,
        active,
        TRIM(match_type) AS match_type,
        TRIM(description_pattern) AS description_pattern,
        date_from,
        date_to,
        amount_min,
        amount_max,
        account,
        source,
        TRIM(category) AS category,
        TRIM(categorization_description) AS categorization_description,
        TRIM(family_member) AS family_member,
        TRIM(notes) AS notes
FROM
        {{ source('raw', 'category_rules') }}