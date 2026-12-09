/*
 * Маршрутите: кой адрес коя страница показва.
 * Адресите са същите като в backend/web/urls.py, за да работят връзките от известията и от асистента.
 * Някои адреси показват различна страница според ролята (напр. /missions/ за ученик и за учител).
 */
import { useEffect } from "react";
import { Navigate, Route, Routes, useLocation } from "react-router-dom";
import Layout from "./components/Layout";
import { LoadError, Loading } from "./components/ui";
import { useSession } from "./session";
import Assistant from "./pages/Assistant";
import Guilds from "./pages/Guilds";
import ChallengeForm from "./pages/ChallengeForm";
import GuildLead from "./pages/GuildLead";
import GuildWall from "./pages/GuildWall";
import Portfolio, { Certificate } from "./pages/Portfolio";
import QuestDetail from "./pages/QuestDetail";
import QuestForm from "./pages/QuestForm";
import Quests from "./pages/Quests";
import Home from "./pages/Home";
import Landing from "./pages/Landing";
import Leaderboard from "./pages/Leaderboard";
import Login from "./pages/Login";
import MissionDetail from "./pages/MissionDetail";
import MissionForm from "./pages/MissionForm";
import Missions from "./pages/Missions";
import NotFound from "./pages/NotFound";
import Notifications from "./pages/Notifications";
import Password from "./pages/Password";
import Profile from "./pages/Profile";
import Purchases from "./pages/Purchases";
import Reports from "./pages/Reports";
import Review from "./pages/Review";
import Rewards from "./pages/Rewards";
import Shop from "./pages/Shop";
import SitePage from "./pages/SitePage";
import TeacherGuilds from "./pages/TeacherGuilds";
import TeacherMissions from "./pages/TeacherMissions";
import TestAttempt from "./pages/TestAttempt";
import TestCreate from "./pages/TestCreate";
import TestEdit from "./pages/TestEdit";
import TestSession from "./pages/TestSession";
import Tests from "./pages/Tests";

/**
 * Пуска само влезли потребители с някоя от ролите. Без вход: към страницата за вход.
 * Правата се проверяват и на сървъра; това тук е само за удобство.
 */
function Only({ roles, children }) {
  const { user } = useSession();
  const location = useLocation();
  if (!user) return <Navigate to={`/login/?next=${encodeURIComponent(location.pathname + location.search)}`} replace />;
  if (user.must_change_password) return <Navigate to="/password/" replace />;
  // "leader" не е роля, а ученик ръководител на гилдия (user.leads – гилдиите, които води)
  const leader = roles?.includes("leader") && user.leads?.length > 0;
  if (roles && !roles.includes(user.role) && !leader) return <NotFound />;
  return children;
}

/** Една и съща страница за ученик и за учител показва различно съдържание. */
function ByRole({ student, teacher }) {
  const { user } = useSession();
  return user.role === "teacher" ? teacher : student;
}

function Start() {
  const { user } = useSession();
  useEffect(() => {
    if (user?.role === "admin") window.location.assign("/admin/");
  }, [user]);
  if (!user) return <Landing />;
  if (user.must_change_password) return <Navigate to="/password/" replace />;
  if (user.role === "teacher") return <Navigate to="/review/" replace />;
  if (user.role === "admin") return <Loading />;
  return <Home />;
}

const S = ["student"];
const T = ["teacher"];
const ST = ["student", "teacher"];
const TL = ["teacher", "leader"]; // учител или ученик ръководител на гилдия

export default function App() {
  const session = useSession();
  if (!session.ready) {
    return session.error ? <div className="main"><LoadError error={session.error} retry={session.refresh} /></div> : <Loading />;
  }
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<Start />} />
        <Route path="login" element={<Login />} />
        <Route path="password" element={<Password />} />
        <Route path="terms" element={<SitePage slug="terms" />} />
        <Route path="privacy" element={<SitePage slug="privacy" />} />

        <Route path="missions" element={<Only roles={ST}><ByRole student={<Missions />} teacher={<TeacherMissions />} /></Only>} />
        <Route path="missions/new" element={<Only roles={TL}><MissionForm /></Only>} />
        <Route path="homework/new" element={<Only roles={T}><MissionForm homework /></Only>} />
        <Route path="missions/:id" element={<Only roles={ST}><MissionDetail /></Only>} />
        <Route path="missions/:id/edit" element={<Only roles={TL}><MissionForm edit /></Only>} />

        <Route path="notifications" element={<Only roles={S}><Notifications /></Only>} />
        <Route path="shop" element={<Only roles={S}><Shop /></Only>} />
        <Route path="leaderboard" element={<Only roles={ST}><Leaderboard /></Only>} />
        <Route path="profile" element={<Only><Profile /></Only>} />
        <Route path="assistant" element={<Only roles={ST}><Assistant /></Only>} />
        <Route path="reports" element={<Only roles={ST}><Reports /></Only>} />

        <Route path="review" element={<Only roles={T}><Review /></Only>} />
        <Route path="purchases" element={<Only roles={T}><Purchases /></Only>} />
        <Route path="rewards" element={<Only roles={T}><Rewards /></Only>} />

        <Route path="guilds" element={<Only roles={ST}><ByRole student={<Guilds />} teacher={<TeacherGuilds />} /></Only>} />
        <Route path="guilds/:id/lead" element={<Only roles={S}><GuildLead /></Only>} />
        <Route path="guilds/:id/wall" element={<Only roles={ST}><GuildWall /></Only>} />
        <Route path="challenges/new" element={<Only roles={TL}><ChallengeForm /></Only>} />
        <Route path="portfolio" element={<Only roles={S}><Portfolio /></Only>} />
        <Route path="portfolio/certificate" element={<Only roles={S}><Certificate /></Only>} />
        <Route path="quests" element={<Only roles={ST}><Quests /></Only>} />
        <Route path="quests/new" element={<Only roles={TL}><QuestForm /></Only>} />
        <Route path="quests/:id" element={<Only roles={ST}><QuestDetail /></Only>} />
        <Route path="quests/:id/edit" element={<Only roles={TL}><QuestForm edit /></Only>} />
        <Route path="tests" element={<Only roles={TL}><Tests /></Only>} />
        <Route path="tests/new" element={<Only roles={TL}><TestCreate /></Only>} />
        <Route path="tests/:id" element={<Only roles={TL}><TestEdit /></Only>} />
        <Route path="tests/attempt/:id" element={<Only roles={S}><TestAttempt /></Only>} />
        <Route path="tests/sessions/:id" element={<Only roles={TL}><TestSession /></Only>} />

        <Route path="*" element={<NotFound />} />
      </Route>
    </Routes>
  );
}
