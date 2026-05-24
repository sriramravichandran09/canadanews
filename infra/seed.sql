-- Sample news sources for local development.
INSERT INTO news_sources (name, base_url, logo_url, topic, reliability_rating) VALUES
  ('CBC News',          'https://www.cbc.ca',                  'https://www.cbc.ca/favicon.ico',  'general',     10),
  ('CTV News',          'https://www.ctvnews.ca',              NULL,                              'general',     9),
  ('Global News',       'https://globalnews.ca',               NULL,                              'general',     9),
  ('The Globe and Mail','https://www.theglobeandmail.com',     NULL,                              'general',     10),
  ('Toronto Star',      'https://www.thestar.com',             NULL,                              'general',     9),
  ('IRCC Newsroom',     'https://www.canada.ca/en/immigration-refugees-citizenship.html', NULL,  'immigration', 10),
  ('Open Parliament',   'https://openparliament.ca',           NULL,                              'politics',    9),
  ('CREA',              'https://www.crea.ca',                 NULL,                              'housing',     9),
  ('CMHC',              'https://www.cmhc-schl.gc.ca',         NULL,                              'housing',     10),
  ('DesRosiers Auto',   'https://desrosiers.ca',               NULL,                              'automotive',  8)
ON CONFLICT (name) DO NOTHING;
