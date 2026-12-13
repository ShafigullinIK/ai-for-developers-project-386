import { getHealth } from "./generated/sdk.gen";

const output = document.querySelector<HTMLOutputElement>("#api-health");

if (output) {
  void updateHealth(output);
}

async function updateHealth(element: HTMLOutputElement): Promise<void> {
  try {
    const { data } = await getHealth({
      baseUrl: window.location.origin,
      throwOnError: true,
    });
    element.value = data.status === "ok" ? "API доступен" : "API недоступен";
  } catch {
    element.value = "API недоступен";
  }
}
