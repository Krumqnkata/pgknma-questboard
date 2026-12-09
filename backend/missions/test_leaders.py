"""
Гилдии „от ученици за ученици“: учениците ръководители предлагат мисии и правят
първа проверка, но не дават точки и не виждат истинските имена на другите.
"""
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse

from accounts.models import Guild, User
from accounts.testing import AppClientMixin, make_mission, make_student, make_teacher
from badges.models import StudentBadge
from economy.services import xp_total
from notifications.models import Notification

from .leaders import can_peer_check, peer_check
from .models import Claim, MissionProposal
from .services import GameRuleError, submit_claim


class LeaderBase(AppClientMixin, TestCase):
    def setUp(self):
        self.techies = Guild.objects.get(icon="wrench")
        self.teacher = make_teacher()
        self.techies.leaders.add(self.teacher)
        self.leader = make_student("vodach@example.com", "Водач")      # Техничари
        self.other = make_student("drug@example.com", "Друг")
        self.techies.student_leaders.add(self.leader)
        self.mission = make_mission(self.teacher, guild=self.techies)
        self.claim = submit_claim(self.other, self.mission, "Направих го: снимка в класа.")


class PeerCheckTests(LeaderBase):
    def test_leader_checks_but_gives_no_points(self):
        self.as_user(self.leader)
        self.post_ok(f"claims/{self.claim.pk}/peer/", {"verdict": "good", "comment": "Има снимка."})
        self.claim.refresh_from_db()
        self.assertEqual((self.claim.status, self.claim.peer_verdict), (Claim.Status.PENDING, "good"))
        self.assertEqual(xp_total(self.other), 0)

    def test_teacher_sees_the_check(self):
        peer_check(self.leader, self.claim, "missing", "Липсва снимката на робота.")
        self.as_user(self.teacher)
        claim = next(item for item in self.get_ok("review/")["claims"] if item["id"] == self.claim.pk)
        self.assertEqual(claim["peer"], {"verdict": "missing", "label": "липсва нещо",
                                         "comment": "Липсва снимката на робота.", "by": "Водач"})

    def test_missing_needs_a_comment(self):
        with self.assertRaisesMessage(GameRuleError, "какво липсва"):
            peer_check(self.leader, self.claim, "missing", "")

    def test_own_claim_and_other_guilds_are_not_checked(self):
        own = submit_claim(self.leader, make_mission(self.teacher, title="Друга"), "моето")
        self.assertFalse(can_peer_check(self.leader, own))
        artists = make_mission(self.teacher, title="Рисунка", guild=Guild.objects.get(icon="brush"))
        self.assertFalse(can_peer_check(self.leader, submit_claim(self.other, artists, "рисунка")))

    def test_ordinary_member_cannot_check(self):
        member = make_student("chlen@example.com", "Член")
        self.as_user(member)
        self.post_fails(f"claims/{self.claim.pk}/peer/", {"verdict": "good"}, text="не своите")

    def test_leader_who_left_the_guild_loses_the_rights(self):
        User.objects.filter(pk=self.leader.pk).update(guild=Guild.objects.get(icon="brush"))
        self.leader.refresh_from_db()
        self.assertFalse(can_peer_check(self.leader, self.claim))

    def test_leader_sees_evidence_files_only_while_pending(self):
        picture = SimpleUploadedFile("a.png", _png(), content_type="image/png")
        claim = submit_claim(make_student("snimka@example.com", "Снимка"), make_mission(self.teacher, title="Снимай"),
                             "", files=[picture])
        url = reverse("evidence_file", args=[claim.files.get().pk])
        self.as_user(self.leader)
        self.assertEqual(self.client.get(url).status_code, 200)
        Claim.objects.filter(pk=claim.pk).update(status=Claim.Status.APPROVED)
        self.assertEqual(self.client.get(url).status_code, 404)


class LeadPageTests(LeaderBase):
    def test_page_uses_nicknames_only(self):
        User.objects.filter(pk=self.other.pk).update(first_name="Иванка", last_name="Петрова")
        self.as_user(self.leader)
        data = self.get_ok(f"guilds/{self.techies.pk}/lead/")
        self.assertEqual([claim["student"] for claim in data["claims"]], ["Друг"])
        text = str(data)
        self.assertNotIn("Иванка", text)
        self.assertNotIn("Петрова", text)
        self.assertNotIn(self.other.email, text)

    def test_guild_list_shows_the_link(self):
        self.as_user(self.leader)
        techies = next(guild for guild in self.get_ok("guilds/")["guilds"] if guild["id"] == self.techies.pk)
        self.assertTrue(techies["i_lead"])
        self.assertEqual(techies["student_leaders"], ["Водач"])

    def test_others_cannot_open_the_page(self):
        self.as_user(self.other)
        response = self.client.get(f"/api/app/guilds/{self.techies.pk}/lead/")
        self.assertEqual(response.status_code, 403)


class ProposalTests(LeaderBase):
    def propose(self, title="Робот от картон"):
        self.as_user(self.leader)
        self.post_ok(f"guilds/{self.techies.pk}/propose/",
                     {"title": title, "description": "Правим робот.", "criteria": "Снимка на робота."}, form=True)
        return MissionProposal.objects.get(title=title)

    def test_teacher_turns_it_into_a_mission(self):
        proposal = self.propose()
        self.as_user(self.teacher)
        self.assertEqual([item["id"] for item in self.get_ok("guilds/")["proposals"]], [proposal.pk])
        form = self.get_ok(f"missions/new/?proposal={proposal.pk}")
        values = {field["name"]: field["value"] for field in form["form"]["fields"]}
        self.assertEqual((values["title"], values["guild"]), ("Робот от картон", str(self.techies.pk)))

        response = self.client.post(f"/api/app/missions/new/?proposal={proposal.pk}", {
            **{name: value for name, value in values.items() if value not in (None, [], False)},
            "xp": 40, "deadline": "2099-01-01T12:00",
        })
        self.assertEqual(response.status_code, 200, response.content)
        proposal.refresh_from_db()
        self.assertEqual(proposal.status, MissionProposal.Status.ACCEPTED)
        self.assertEqual(proposal.mission.title, "Робот от картон")
        self.assertTrue(Notification.objects.filter(user=self.leader, kind=Notification.Kind.PROPOSAL).exists())

    def test_teacher_declines_with_a_reason(self):
        proposal = self.propose()
        self.as_user(self.teacher)
        self.post_ok(f"proposals/{proposal.pk}/decline/", {"reason": "Вече има такава мисия."})
        proposal.refresh_from_db()
        self.assertEqual((proposal.status, proposal.answer), (MissionProposal.Status.DECLINED, "Вече има такава мисия."))

    def test_only_leaders_propose(self):
        self.as_user(self.other)
        response = self.post(f"guilds/{self.techies.pk}/propose/",
                             {"title": "Нещо", "description": "о", "criteria": "к"}, form=True)
        self.assertEqual(response.status_code, 403)

    def test_teacher_of_another_guild_does_not_answer(self):
        proposal = self.propose()
        stranger = make_teacher("drug.uchitel@example.com")
        Guild.objects.get(icon="brush").leaders.add(stranger)
        self.as_user(stranger)
        self.assertEqual(self.get_ok("guilds/")["proposals"], [])
        self.post_fails(f"proposals/{proposal.pk}/decline/", {"reason": "Не."}, text="не е за ваша")


class LeaderAdminTests(TestCase):
    def setUp(self):
        self.client.force_login(User.objects.create_superuser("admin@example.com", "парола-за-теста"))
        self.techies = Guild.objects.get(icon="wrench")

    def save(self, leaders):
        return self.client.post(reverse("admin:accounts_guild_change", args=[self.techies.pk]), {
            "name": self.techies.name, "icon": self.techies.icon, "color": self.techies.color,
            "description": self.techies.description, "student_leaders": [user.pk for user in leaders],
        })

    def test_member_becomes_leader_and_gets_the_badge(self):
        student = make_student()  # Техничари
        self.save([student])
        self.assertEqual(list(self.techies.student_leaders.all()), [student])
        self.assertTrue(StudentBadge.objects.filter(student=student, badge__rule="leader").exists())

    def test_only_members_can_lead(self):
        outsider = make_student(guild_name="Артисти")
        response = self.save([outsider])
        self.assertContains(response, "Не са членове на гилдията")
        self.assertFalse(self.techies.student_leaders.exists())


def _png():
    import io

    from PIL import Image

    buffer = io.BytesIO()
    Image.new("RGB", (4, 4), "red").save(buffer, "PNG")
    return buffer.getvalue()
