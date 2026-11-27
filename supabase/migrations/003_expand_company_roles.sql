-- Expand company role catalogs beyond SWE/ML-only seeds.
-- Every major tech company gets multi-track roles so role search
-- works fully even when live LLM research is unavailable.

-- Full-stack / backend / frontend tracks
INSERT INTO roles (company_id, title, level, focus_areas, description)
SELECT c.id, r.title, r.level, r.focus_areas::text[], r.description
FROM companies c
CROSS JOIN (VALUES
  ('Full Stack Engineer', 'mid', '{"javascript", "api-design", "system-design", "react", "node"}', 'Cross-stack product engineering'),
  ('Backend Engineer', 'mid', '{"api-design", "databases", "system-design", "distributed-systems"}', 'Server-side systems'),
  ('Frontend Engineer', 'mid', '{"javascript", "react", "css", "system-design"}', 'Client-side product UI'),
  ('Software Engineer Intern', 'intern', '{"arrays", "oops", "sql", "strings"}', 'Internship software track'),
  ('Graduate Software Engineer', 'junior', '{"arrays", "strings", "sql", "basic-algorithms"}', 'New-grad software track'),
  ('Senior Software Engineer', 'senior', '{"system-design", "distributed-systems", "architecture", "graphs"}', 'Senior IC software track')
) AS r(title, level, focus_areas, description)
WHERE c.is_active = TRUE
ON CONFLICT (company_id, title, level) DO NOTHING;

-- Data / ML / AI tracks
INSERT INTO roles (company_id, title, level, focus_areas, description)
SELECT c.id, r.title, r.level, r.focus_areas::text[], r.description
FROM companies c
CROSS JOIN (VALUES
  ('Data Engineer', 'mid', '{"sql", "data-modeling", "system-design", "etl"}', 'Data pipelines and warehouses'),
  ('Data Scientist', 'mid', '{"statistics", "python", "machine-learning", "sql"}', 'Analytics and modeling'),
  ('Machine Learning Engineer', 'mid', '{"deep-learning", "ml-system-design", "python", "mlops"}', 'Production ML systems'),
  ('AI Engineer', 'mid', '{"machine-learning", "python", "system-design", "llm"}', 'Applied AI systems'),
  ('ML Engineer Intern', 'intern', '{"python", "statistics", "ml-basics", "sql"}', 'ML internship track')
) AS r(title, level, focus_areas, description)
WHERE c.is_active = TRUE
ON CONFLICT (company_id, title, level) DO NOTHING;

-- Infrastructure / quality / security tracks
INSERT INTO roles (company_id, title, level, focus_areas, description)
SELECT c.id, r.title, r.level, r.focus_areas::text[], r.description
FROM companies c
CROSS JOIN (VALUES
  ('DevOps Engineer', 'mid', '{"linux", "ci-cd", "system-design", "bash"}', 'Delivery and operations'),
  ('SRE', 'mid', '{"linux", "system-design", "networking", "observability"}', 'Site reliability'),
  ('QA Engineer', 'mid', '{"testing", "automation", "system-design", "sql"}', 'Quality engineering'),
  ('Security Engineer', 'mid', '{"security", "networking", "system-design", "cryptography"}', 'Application and cloud security'),
  ('Platform Engineer', 'mid', '{"linux", "ci-cd", "system-design", "cloud"}', 'Internal developer platform')
) AS r(title, level, focus_areas, description)
WHERE c.is_active = TRUE
ON CONFLICT (company_id, title, level) DO NOTHING;

-- Product / architecture tracks
INSERT INTO roles (company_id, title, level, focus_areas, description)
SELECT c.id, r.title, r.level, r.focus_areas::text[], r.description
FROM companies c
CROSS JOIN (VALUES
  ('Product Manager', 'mid', '{"product-strategy", "analytics", "behavioral", "system-design"}', 'Product leadership'),
  ('Technical Program Manager', 'mid', '{"project-management", "system-design", "behavioral"}', 'Technical program delivery'),
  ('Solutions Architect', 'senior', '{"system-design", "cloud", "behavioral", "communication"}', 'Customer/system architecture')
) AS r(title, level, focus_areas, description)
WHERE c.is_active = TRUE
ON CONFLICT (company_id, title, level) DO NOTHING;
