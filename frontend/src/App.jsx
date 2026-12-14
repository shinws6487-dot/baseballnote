import { Navigate, Route, Routes } from 'react-router-dom'
import { RequireAuth } from './auth.jsx'
import AuthPage from './pages/AuthPage.jsx'
import Home from './pages/Home.jsx'
import Upload from './pages/Upload.jsx'
import Analyzing from './pages/Analyzing.jsx'
import Result from './pages/Result.jsx'
import Compare from './pages/Compare.jsx'
import Trends from './pages/Trends.jsx'
import Community from './pages/Community.jsx'
import GroupFeed from './pages/GroupFeed.jsx'
import GroupMembers from './pages/GroupMembers.jsx'
import NewPost from './pages/NewPost.jsx'
import PostDetail from './pages/PostDetail.jsx'
import Notifications from './pages/Notifications.jsx'
import Privacy from './pages/Privacy.jsx'
import Account from './pages/Account.jsx'
import AiPage from './pages/AiPage.jsx'
import MyAssignments from './pages/MyAssignments.jsx'
import TeamAssignments from './pages/TeamAssignments.jsx'
import TeamCompare from './pages/TeamCompare.jsx'
import TeamOverview from './pages/TeamOverview.jsx'
import TeamReports from './pages/TeamReports.jsx'
import Workload from './pages/Workload.jsx'

const guard = (el) => <RequireAuth>{el}</RequireAuth>

export default function App() {
  return (
    <div className="app">
      <Routes>
        <Route path="/login" element={<AuthPage mode="login" />} />
        <Route path="/signup" element={<AuthPage mode="signup" />} />
        {/* 개인정보 처리방침은 가입 전에도 읽을 수 있어야 해서 로그인 없이 열려요 */}
        <Route path="/privacy" element={<Privacy />} />

        <Route path="/" element={guard(<Home />)} />
        <Route path="/upload" element={guard(<Upload />)} />
        <Route path="/analyzing/:id" element={guard(<Analyzing />)} />
        <Route path="/result/:id" element={guard(<Result />)} />
        <Route path="/compare" element={guard(<Compare />)} />
        <Route path="/trends" element={guard(<Trends />)} />
        <Route path="/ai" element={guard(<AiPage />)} />
        <Route path="/account" element={guard(<Account />)} />
        <Route path="/workload" element={guard(<Workload />)} />

        <Route path="/community" element={guard(<Community />)} />
        <Route path="/community/new" element={guard(<NewPost />)} />
        <Route path="/community/post/:id" element={guard(<PostDetail />)} />
        <Route path="/community/:id" element={guard(<GroupFeed />)} />
        <Route path="/community/:id/members" element={guard(<GroupMembers />)} />
        <Route path="/notifications" element={guard(<Notifications />)} />
        <Route path="/assignments" element={guard(<MyAssignments />)} />
        <Route path="/community/:id/assignments" element={guard(<TeamAssignments />)} />
        <Route path="/community/:id/reports" element={guard(<TeamReports />)} />
        <Route path="/admin/reports" element={guard(<TeamReports operator />)} />
        <Route path="/community/:id/overview" element={guard(<TeamOverview />)} />
        <Route path="/community/:id/compare/:userId" element={guard(<TeamCompare />)} />

        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </div>
  )
}
