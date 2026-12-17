import random
import unittest
from detectors import measure, paraphrase, verbatim_general, verbatim_reference, guarded
from analyze import FIELDS, partition, replay, scan


def distinct(n):
    return "".join(chr(0x0100+i) for i in range(n))


class VerbatimTests(unittest.TestCase):
    def test_exact_reference_boundary(self):
        text="prefix"+distinct(120)*5
        self.assertEqual(verbatim_reference(text).fire,606)
        self.assertIsNone(verbatim_reference(text[:-1]))
        self.assertEqual(verbatim_reference(text).copies,5)

    def test_spec_gates_larger_period_at_correct_prefix(self):
        for period in (121,137,191):
            for prefix in ("abc","A"*23,"B"*40):
                text=prefix+distinct(period)*5
                self.assertIsNone(verbatim_reference(text))
                self.assertEqual(verbatim_general(text).fire,len(text))
                self.assertIsNone(verbatim_general(text[:-1]))

    def test_suffix_does_not_change_earliest_signal(self):
        t="prefix"+distinct(137)*5
        self.assertEqual(verbatim_general(t+distinct(120)*6).fire,len(t))
        self.assertIsNone(verbatim_general(distinct(805)))

    def test_spec_vs_slow_oracle(self):
        rng=random.Random(18)
        for i in range(15):
            block="".join(rng.choices("abcdef",k=rng.randrange(120,150)))
            text="!"*i+block*5+("#"*15 if i%2 else "")
            want=min((a+5*d for a in range(len(text)-599)
                      for d in range(120,(len(text)-a)//5+1)
                      if text[a:a+4*d]==text[a+d:a+5*d]),default=None)
            observed=verbatim_general(text)
            self.assertEqual(observed.fire if observed else None,want)


class PTests(unittest.TestCase):
    def test_punctuation_and_whitespace_thresholds(self):
        joined=" ".join(f"word{i}" for i in range(300))
        self.assertEqual(paraphrase(joined)["p"],"REPETITION")
        self.assertEqual(paraphrase(joined)["p_at"],len(joined))
        self.assertEqual(paraphrase(joined.rpartition(" ")[0])["p"],"SUSPECT")
        self.assertEqual(paraphrase(joined.replace(" ",";"))["p"],"OK")
        self.assertIsNone(guarded(joined,measure(joined))[0])

    def test_pairs_reuse_one_scored_endpoint(self):
        clause="This exact clause is long enough and eligible."
        raw=clause*14
        out=paraphrase(raw)
        self.assertEqual(out["p_pairs"],13)
        self.assertEqual(out["p_pair_at"],len(clause)*11)
        self.assertEqual(paraphrase(clause*10)["p"],"SUSPECT")

    def test_raw_code_does_not_trigger_guard(self):
        marker=chr(96)*3
        code=marker+"python\n"+distinct(137)*6+"\n"+marker
        result=measure(code)
        self.assertTrue(result["v"])
        self.assertIsNone(guarded(code,result)[0])

    def test_guard_uses_positive_prefix_and_f_requires_fresh_repetition(self):
        text=distinct(137)*10
        first,second,_=guarded(text,measure(text))
        self.assertEqual((first,second),(685,1370))
        head=text[:first]
        self.assertEqual(guarded(head,measure(head))[:2],(first,None))


class ReplayTests(unittest.TestCase):
    def test_offline_scan_exports_only_text_free_columns(self):
        text = distinct(120) * 6
        row = scan({"condition": "example", "task_id": "Example/1", "reasoning": text,
                    "generated_tokens": 720, "decode_ms": 2000, "max_tokens": 721,
                    "expanded_pass": True, "archive_response": "do-not-export"})
        self.assertEqual(set(row), set(FIELDS))
        self.assertEqual(row["C_at_token"], 600)
        self.assertEqual(row["reasoning_present"], 1)
        self.assertNotIn(text, str(row))
        self.assertNotIn("do-not-export", str(row))

    def test_pass_labels_cannot_change_a_trigger(self):
        reason=distinct(120)*6
        meta=dict(row_id="one",cohort="eight-way",condition="safe",task="Example/1",
                  partition=partition("Example/1"),generated_tokens=720)
        m={"reasoning":measure(reason),"final_raw":measure("")}
        times=[]
        for p in (True, False, None):
            sim=list(replay(meta|dict(expanded_pass=p),m,reason,"","",None,(600,720,"verbatim")))
            times.append([(r["strategy"],r["detect_char"],r["estimated_tokens_avoided"]) for r in sim])
        self.assertTrue(times[0]==times[1]==times[2])
        self.assertIn(("C",600,120),times[0])
        self.assertIn(("F",720,0),times[0])

    def test_full_prefix_in_first_archived_chunk(self):
        reason=distinct(120)*6
        meta=dict(row_id="one",cohort="eight-way",condition="safe",task="Example/1",
                  partition="held-out",generated_tokens=720)
        m={"reasoning":measure(reason),"final_raw":measure("")}
        rows=list(replay(meta,m,reason,"","",{"reasoning":[550,610,720]},(600,720,"verbatim")))
        cut=next(row for row in rows if row["strategy"]=="C")
        self.assertEqual(cut["delivered_char"],610)
        self.assertEqual(cut["estimated_tokens_avoided"],110)


if __name__=="__main__":
    unittest.main()
