"""UI component tests. Pure-Python checks always run; full app tests run only
when Streamlit is installed (e.g. inside the project's virtual environment)."""
import os
import shutil
import sys
import tempfile
import unittest
import xml.dom.minidom
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from ui import components  # noqa: E402
from ui.avatar import vera_data_uri, vera_img, vera_svg  # noqa: E402
from ui.theme import CSS, PALETTE  # noqa: E402

try:
    from streamlit.testing.v1 import AppTest
    HAVE_STREAMLIT = True
except ImportError:  # system Python without Streamlit
    HAVE_STREAMLIT = False


class TestAvatar(unittest.TestCase):
    def test_valid_accessible_svg(self):
        doc = xml.dom.minidom.parseString(vera_svg())
        svg = doc.documentElement
        self.assertEqual(svg.tagName, "svg")
        self.assertEqual(svg.getAttribute("role"), "img")
        self.assertIn("VERA", doc.getElementsByTagName("title")[0].firstChild.data)
        desc = doc.getElementsByTagName("desc")[0].firstChild.data
        for feature in ("wig", "gown", "glasses"):
            self.assertIn(feature, desc)

    def test_no_external_resources(self):
        svg = vera_svg()
        self.assertNotIn("http://", svg.replace("http://www.w3.org/2000/svg", ""))
        self.assertNotIn("https://", svg)

    def test_img_and_data_uri(self):
        self.assertTrue(vera_data_uri().startswith("data:image/svg+xml;base64,"))
        tag = vera_img(40)
        self.assertIn('width="40"', tag)
        self.assertIn('alt="VERA"', tag)


class TestTheme(unittest.TestCase):
    def test_palette(self):
        expected = {"#FFFFFF", "#829BB5", "#A9BBCD", "#EEF3F7", "#24364B", "#F5F7F9", "#DCE4EC"}
        self.assertEqual(set(PALETTE.values()), expected)
        for colour in expected:
            self.assertIn(colour, CSS)

    def test_no_neon_or_heavy_effects(self):
        self.assertNotIn("linear-gradient", CSS)
        self.assertNotIn("box-shadow: 0", CSS)


class TestComponents(unittest.TestCase):
    def test_user_text_is_escaped(self):
        out = components.chat_bubble("user", "<script>alert(1)</script> **hi**")
        self.assertNotIn("<script>", out)
        self.assertIn("&lt;script&gt;", out)
        self.assertIn("<strong>hi</strong>", out)

    def test_bullets_and_breaks(self):
        html = components.format_message("Intro\n- one\n- two\nEnd")
        self.assertIn("<ul><li>one</li><li>two</li></ul>", html)
        self.assertIn("Intro<br/>", html)

    def test_vera_bubble_has_avatar(self):
        self.assertIn("data:image/svg+xml", components.chat_bubble("vera", "Hello"))
        self.assertNotIn("data:image/svg+xml", components.chat_bubble("user", "Hello"))

    def test_icons_for_all_departments(self):
        from agents import DEPARTMENTS
        for key in DEPARTMENTS:
            self.assertIn(key, components.ICONS)
            xml.dom.minidom.parseString(components.icon(key))

    def test_steps(self):
        html = components.steps(["A", "B", "C"], 1)
        self.assertIn('class="va-step done">A', html)
        self.assertIn('class="va-step current">B', html)
        self.assertIn('class="va-step ">C', html)


@unittest.skipUnless(HAVE_STREAMLIT, "Streamlit not installed in this Python")
class TestAppPages(unittest.TestCase):
    PAGES = ["home", "chat", "services", "authorities", "ask", "cases", "review", "help", "free", "pro", "barristers",
             "dashboard", "privacy"]

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        # AppTest cannot simulate chat attachments, so they are switched off here.
        self.env = mock.patch.dict(os.environ, {"VERA_DB_PATH": os.path.join(self.tmp, "app.db"),
                                                "VERA_CHAT_ATTACHMENTS": "false",
                                                "VERA_ADMIN_CODE": "unit-test-admin-code"})
        self.env.start()
        for mod in ("config", "access"):
            sys.modules.pop(mod, None)
        import streamlit as st
        st.cache_resource.clear()
        self.at = AppTest.from_file(os.path.join(ROOT, "app.py"), default_timeout=120)
        self.at.run()

    def tearDown(self):
        self.env.stop()
        for mod in ("config",):
            sys.modules.pop(mod, None)
        shutil.rmtree(self.tmp, ignore_errors=True)

    def go(self, page):
        self.at.sidebar.radio[1].set_value(page).run()

    def assert_clean(self):
        self.assertFalse(self.at.exception)
        for e in self.at.error:
            self.assertNotIn("Something went wrong", e.value)

    def test_all_pages_render_both_languages(self):
        for lang in ("en", "bn"):
            self.at.sidebar.radio[0].set_value(lang).run()
            for p in self.PAGES:
                self.go(p)
                self.assert_clean()

    def test_home_content(self):
        text = " ".join(m.value for m in self.at.markdown)
        self.assertIn("Justice should be accessible to everyone.", text)
        self.assertIn("Meet VERA, your AI-assisted international justice and accountability assistant.", text)
        self.assertIn("Human-led. AI-assisted. Global.", text)
        labels = [b.label for b in self.at.button]
        for label in ("Talk to VERA", "Submit a Case", "Explore Justice Services"):
            self.assertIn(label, labels)

    def test_chat_journey(self):
        self.go("chat")
        self.at.chat_input[0].set_value("My landlord kept my deposit").run()
        [b for b in self.at.button if b.key == "qr_UK"][0].click().run()
        [b for b in self.at.button if b.key == "qr_skip_all"][0].click().run()
        self.assert_clean()
        self.at.checkbox(key="chat_consent").check().run()
        [b for b in self.at.button if b.key == "chat_save"][0].click().run()
        ref = self.at.session_state["chat_ref"]
        self.assertTrue(ref.startswith("VERA-"))
        [b for b in self.at.button if b.key == "chat_review"][0].click().run()
        self.go("review")
        self.assert_clean()
        self.assertTrue(any("va-step current" in m.value for m in self.at.markdown))

    def test_service_card_starts_chat(self):
        [b for b in self.at.button if b.key == "home_svc_medical"][0].click().run()
        self.assertEqual(self.at.session_state["page"], "chat")
        self.assertEqual(self.at.session_state["chat"].preset_department, "medical")

    def test_example_case_complaint_workflow_renders(self):
        self.go("cases")
        [b for b in self.at.button if b.key == "add_example"][0].click().run()
        self.assert_clean()
        text = " ".join(m.value for m in self.at.markdown)
        self.assertIn("Complaint and referral", text)
        self.assertIn("va-steps", text)
        self.assertTrue(any("FICTIONAL" in m.value for m in self.at.markdown))

    def test_authority_directory_page(self):
        self.go("authorities")
        self.assert_clean()
        self.assertTrue(any("not regulators or enforcement authorities" in i.value for i in self.at.info))
        self.assertTrue(any("Legal powers and mandate" in m.value for m in self.at.markdown))

    def test_no_self_selected_professional_role(self):
        self.go("privacy")
        self.assertFalse([s for s in self.at.selectbox if s.label == "Role"])
        self.go("barristers")
        self.assertTrue(any("cannot be self-selected" in w.value for w in self.at.warning))
        self.at.sidebar.radio[1].set_value("privacy").run()
        self.at.text_input(key="pro_code").set_value("VERA-PRO-not-a-real-code")
        [b for b in self.at.button if b.key == "pro_sign_in"][0].click().run()
        self.assertEqual(self.at.session_state["role"], "public")


if __name__ == "__main__":
    unittest.main()


@unittest.skipUnless(HAVE_STREAMLIT, "Streamlit not installed in this Python")
class TestPublicDemoApp(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.env = mock.patch.dict(os.environ, {"VERA_DB_PATH": os.path.join(self.tmp, "pub.db"),
                                                "VERA_CHAT_ATTACHMENTS": "false", "VERA_PUBLIC_DEMO": "true"})
        self.env.start()
        sys.modules.pop("config", None)
        import streamlit as st
        st.cache_resource.clear()
        self.at = AppTest.from_file(os.path.join(ROOT, "app.py"), default_timeout=120)
        self.at.run()

    def tearDown(self):
        self.env.stop()
        sys.modules.pop("config", None)
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_public_demo_banner_and_seeded_data(self):
        self.assertFalse(self.at.exception)
        self.assertTrue(any("PUBLIC DEMO" in c.value for c in self.at.sidebar.caption))
        self.at.sidebar.radio[1].set_value("dashboard").run()
        self.assertFalse(self.at.exception)
        simulated = [m for m in self.at.metric if m.label == "Simulated cases"][0]
        self.assertGreater(int(simulated.value), 0)
