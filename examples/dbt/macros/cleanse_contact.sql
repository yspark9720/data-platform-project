{% macro create_cleanse_contact_function() %}
CREATE OR REPLACE FUNCTION public.cleanse_contact(input_value text, cleanse_type text)
RETURNS text
LANGUAGE plpgsql
AS $$
DECLARE
    cleaned text;
BEGIN
    IF input_value IS NULL THEN
        RETURN NULL;
    END IF;

    IF cleanse_type = 'email' THEN
        cleaned := lower(regexp_replace(input_value, '[^a-zA-Z0-9._@+-]', '', 'g'));
        IF cleaned !~ '^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$' THEN
            RETURN NULL;
        END IF;
        RETURN cleaned;

    ELSIF cleanse_type = 'phone' THEN
        cleaned := regexp_replace(input_value, '[^0-9]', '', 'g');
        IF length(cleaned) = 11 AND left(cleaned, 3) = '010' THEN
            RETURN substring(cleaned, 1, 3) || '-' || substring(cleaned, 4, 4) || '-' || substring(cleaned, 8, 4);
        END IF;
        RETURN NULL;

    ELSIF cleanse_type = 'name' THEN
        cleaned := regexp_replace(input_value, '[^a-zA-Z가-힣 ]', '', 'g');
        cleaned := trim(regexp_replace(cleaned, '\s+', ' ', 'g'));
        IF length(cleaned) = 0 THEN
            RETURN NULL;
        END IF;
        RETURN cleaned;
    END IF;

    RETURN NULL;
END;
$$;
{% endmacro %}
