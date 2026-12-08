/*
 * Условията за ползване и политиката за поверителност. Текстът се пише от администрацията
 * и идва на части (заглавие, абзац, списък). Показва се като обикновен текст, без HTML.
 */
import { useEffect } from "react";
import { useLocation } from "react-router-dom";
import { app } from "../api";
import { dayYear } from "../format";
import { useData, useTitle } from "../hooks";
import { Page, PageHead } from "../components/ui";

export default function SitePage({ slug }) {
  const state = useData(app(`pages/${slug}/`));
  const { hash } = useLocation();
  useTitle(state.data?.title);

  // Връзката от съобщението за бисквитките води направо до раздела (/privacy/#cookies).
  useEffect(() => {
    if (state.data && hash) document.getElementById(hash.slice(1))?.scrollIntoView();
  }, [state.data, hash]);

  return (
    <Page state={state}>
      {(page) => (
        <article className="narrow legal">
          <PageHead title={page.title} text={`Последна промяна: ${dayYear(page.updated_at)} г.`} />
          <div className="panel prose">
            {page.blocks.map((block, index) => {
              if (block.type === "h2") return <h2 key={index} id={block.id || undefined}>{block.text}</h2>;
              if (block.type === "ul") return <ul key={index}>{block.items.map((item, i) => <li key={i}>{item}</li>)}</ul>;
              return <p key={index}>{block.text}</p>;
            })}
          </div>
        </article>
      )}
    </Page>
  );
}
