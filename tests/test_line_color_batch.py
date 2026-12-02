import datetime as dt
import io
import zipfile
import unittest
from scripts.line_color_batch import audit

def fixture():
    b=io.BytesIO()
    with zipfile.ZipFile(b,'w') as z:
        z.writestr('agency.txt','agency_id,agency_name\na,ZVV\n')
        z.writestr('routes.txt','route_id,agency_id,route_short_name,route_type,route_color,route_text_color\nr,a,2,0,FF0000,FFFFFF\ns,a,3,0,,FFFFFF\n')
        z.writestr('trips.txt','route_id,service_id\nr,x\ns,y\n')
        z.writestr('calendar.txt','service_id,monday,tuesday,wednesday,thursday,friday,saturday,sunday,start_date,end_date\nx,1,1,1,1,1,1,1,20260101,20261231\n')
        z.writestr('calendar_dates.txt','service_id,date,exception_type\nx,20261202,2\ny,20261202,1\n')
    return b.getvalue()

class BatchTests(unittest.TestCase):
    def run_audit(self,start,end,published,mapping=None):
        return audit(fixture(),dt.date.fromisoformat(start),dt.date.fromisoformat(end),dt.date(2026,12,2),dt.date.fromisoformat(published) if published else None,mapping or {'r':'VBZ','s':'VBZ'})['records']
    def test_calendar_exception(self):
        rows=self.run_audit('2026-12-02','2026-12-02','2026-01-01')
        self.assertEqual([(r['route_id'],r['status']) for r in rows],[('s','MISSING_COLOR')])
    def test_exact_year(self):
        self.assertEqual(self.run_audit('2026-12-01','2026-12-01','2025-12-02')[0]['status'],'DIRECT_ACCEPTED')
    def test_stale(self):
        self.assertEqual(self.run_audit('2026-12-01','2026-12-01','2025-12-01')[0]['status'],'STALE_REVIEW_REQUIRED')
    def test_unknown_date(self):
        self.assertEqual(self.run_audit('2026-12-01','2026-12-01',None)[0]['status'],'UNKNOWN_SOURCE_DATE')
    def test_unknown_operator(self):
        self.assertEqual(self.run_audit('2026-12-01','2026-12-01','2026-01-01',{'s':'VBZ'})[0]['status'],'UNKNOWN_OPERATOR')

if __name__=='__main__': unittest.main()
