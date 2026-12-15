import unittest
from io import BytesIO
from zipfile import ZipFile
from hashlib import sha256
import json
from unittest.mock import patch
from scripts import p9_report_reference as m

class P9ReferenceTests(unittest.TestCase):
    def test_stale_never_downloads(self):
        with patch.object(m.ledger,"api") as api:
            self.assertIsNone(m.measurement_for_report({},{},"2026-12-15"))
            api.assert_not_called()

    def test_zip_digest_and_layout(self):
        b=BytesIO()
        with ZipFile(b,"w") as z:z.writestr("p9-participation.json",json.dumps({"rows":[]}))
        data=b.getvalue()
        self.assertEqual(m.decode(data,sha256(data).hexdigest()),{"rows":[]})
        with self.assertRaises(ValueError):m.decode(data,"0"*64)

    def test_current_candidate_mismatch_not_reused(self):
        rows=[{"issuer_id":str(i).zfill(10),"symbol":"X"+str(i),"cohorts":["base212"]+(["top20"] if i<20 else []),"reference_session":m.SESSION} for i in range(212)]
        counts={"base212":{"n":212,**dict(zip(m.STATUS_ORDER,m.BASE_COUNTS))},"top20":{"n":20,**dict(zip(m.STATUS_ORDER,m.TOP_COUNTS))}}
        obj={"reference_session":m.SESSION,"method":m.e.VERSION,"rows":rows,"counts":counts,"observed_month_ends":36,"sec_get":650}
        members={r["issuer_id"]:r["symbol"] for r in rows}
        report={"candidates":[{"issuer_id":r["issuer_id"]} for r in rows[:20]]}
        with patch.object(m.e,"validate_row"),patch.object(m.e,"summarize",return_value=counts):
            self.assertEqual(m.validated_measurement(obj,report,members,m.SESSION)[0],rows)
            self.assertIsNone(m.validated_measurement(obj,{"candidates":report["candidates"][:-1]},members,m.SESSION))
            self.assertIsNone(m.validated_measurement(obj,report,members,"2026-12-15"))
        self.assertIn("Tarihsel referans",m.render_reference(False))

if __name__=="__main__":unittest.main()
