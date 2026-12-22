
import { useEffect, useState } from "react";

import AppLayout from "./components/layout/AppLayout";
import type { AppPage } from "./components/layout/AppLayout";

import KnowledgePage from "./features/knowledge/KnowledgePage";
import SearchPage from "./features/search/SearchPage";
import QueryPage from "./features/query/QueryPage";

function getActivePage(): AppPage {
  const hash = window.location.hash.slice(1);

  if (hash === "search" || hash === "query") {
    return hash;
  }

  return "knowledge";
}

export default function App() {
  const [activePage, setActivePage] =
    useState<AppPage>(getActivePage);

  useEffect(() => {
    function handleNavigation() {
      setActivePage(getActivePage());
      window.scrollTo(0, 0);
    }

    window.addEventListener(
      "hashchange",
      handleNavigation,
    );

    return () => {
      window.removeEventListener(
        "hashchange",
        handleNavigation,
      );
    };
  }, []);

  return (
    <AppLayout activePage={activePage}>
      {activePage === "knowledge" && <KnowledgePage />}
      {activePage === "search" && <SearchPage />}
      {activePage === "query" && <QueryPage />}
    </AppLayout>
  );
}
