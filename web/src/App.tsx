import { useEffect, type ReactNode } from "react";
import { Navigate, Route, Routes, useLocation } from "react-router";
import { AppHeader, SiteFooter, SkipLink } from "./components/Shell";
import { RequireAuth, useAuth } from "./lib/auth";
import { AuthScreen } from "./screens/Auth";
import { HistoryScreen } from "./screens/History";
import { LandingView } from "./screens/Landing";
import { NewReviewScreen, ReviewDetailScreen } from "./screens/NewReview";
import { ProjectsScreen } from "./screens/Projects";
import { StateScreen, StatesIndex } from "./screens/States";
import { StatsScreen } from "./screens/Stats";

function AppLayout({ children }: { children: ReactNode }) {
  const { user, signOut } = useAuth();
  return (
    <RequireAuth>
      <div className="min-h-dvh flex flex-col">
        <AppHeader email={user?.email} onSignOut={signOut} />
        <div className="flex-1">{children}</div>
        <SiteFooter />
      </div>
    </RequireAuth>
  );
}

function ScrollToTop() {
  const { pathname } = useLocation();
  useEffect(() => {
    window.scrollTo(0, 0);
  }, [pathname]);
  return null;
}

function Landing() {
  const { user } = useAuth();
  return <LandingView signedIn={!!user} />;
}

export function App() {
  return (
    <>
      <SkipLink />
      <ScrollToTop />
      <Routes>
        <Route path="/" element={<Landing />} />
        <Route path="/signin" element={<AuthScreen mode="signin" />} />
        <Route path="/signup" element={<AuthScreen mode="signup" />} />
        <Route path="/app" element={<Navigate to="/app/review" replace />} />
        <Route path="/app/review" element={<AppLayout><NewReviewScreen /></AppLayout>} />
        <Route path="/app/reviews/:id" element={<AppLayout><ReviewDetailScreen /></AppLayout>} />
        <Route path="/app/history" element={<AppLayout><HistoryScreen /></AppLayout>} />
        <Route path="/app/stats" element={<AppLayout><StatsScreen /></AppLayout>} />
        <Route path="/app/projects" element={<AppLayout><ProjectsScreen /></AppLayout>} />
        <Route path="/states" element={<StatesIndex />} />
        <Route path="/states/:id" element={<StateScreen />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </>
  );
}
