import unittest
from structured_fields import benchmark_flag, region_fields
class T(unittest.TestCase):
 def test_benchmark(self):
  self.assertIs(benchmark_flag({"benchmark":"FREE model X scores 1 (2026)"}),True)
  self.assertIs(benchmark_flag({"benchmark":"Paid flagship X scores 1; no free tier"}),False)
  self.assertIsNone(benchmark_flag({"benchmark":"X scores 1 (2026)"}))
  self.assertIsNone(benchmark_flag({}))
 def test_region(self):
  self.assertEqual(region_fields({})["region_scope"],"unknown")
  r=region_fields({"regions":"Restricted Locations: Cuba, Iran and Russia; no list"})
  self.assertEqual(r["excluded_countries"],["CU","IR","RU"])
  r=region_fields({"regions":"Available only in the 185 countries on the list"})
  self.assertEqual((r["region_scope"],r["supported_country_count"]),("supported-list",185))
if __name__=="__main__":unittest.main()
