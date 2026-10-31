import type { RequirementDetailOut } from "../../api/client";

export function StructureFields({
  aoc,
  rae,
}: Pick<RequirementDetailOut, "aoc" | "rae">) {
  return (
    <div className="grid sm:grid-cols-2 gap-4 text-sm">
      {[
        {
          title: "AOC",
          data: aoc,
          fields: [
            ["action", "Дія"],
            ["object", "Об’єкт"],
            ["condition", "Умова"],
          ],
        },
        {
          title: "RAE",
          data: rae,
          fields: [
            ["role", "Роль"],
            ["action", "Дія"],
            ["entity", "Сутність"],
          ],
        },
      ].map((group) => (
        <section key={group.title}>
          <h3 className="font-semibold mb-2">{group.title}</h3>
          <dl className="space-y-2">
            {group.fields.map(([key, label]) => (
              <div key={key}>
                <dt className="text-[var(--muted)]">{label}</dt>
                <dd className="break-words">
                  {typeof group.data?.[key] === "string" &&
                  group.data[key].trim() ? (
                    group.data[key]
                  ) : (
                    <span className="text-[var(--muted)] italic">
                      Не визначено (порожнє поле)
                    </span>
                  )}
                </dd>
              </div>
            ))}
          </dl>
        </section>
      ))}
    </div>
  );
}

export function RequirementView({
  requirement,
}: {
  requirement: RequirementDetailOut;
}) {
  return (
    <article className="space-y-3 text-sm">
      <h3 className="font-semibold">
        {requirement.custom_id} · {requirement.component}
      </h3>
      <p className="whitespace-pre-wrap">{requirement.text}</p>
      <StructureFields aoc={requirement.aoc} rae={requirement.rae} />
    </article>
  );
}
