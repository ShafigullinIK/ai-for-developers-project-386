import { getAvailability, listCallTypes } from "./generated/sdk.gen";
import type { AvailabilityDay } from "./generated/types.gen";

const callType = document.querySelector<HTMLSelectElement>("#call-type");
const date = document.querySelector<HTMLSelectElement>("#booking-date");
const startTime = document.querySelector<HTMLSelectElement>("#booking-time");
const calendarZone = document.querySelector<HTMLElement>("#calendar-zone");
const status = document.querySelector<HTMLElement>("#booking-status");

if (callType && date && startTime && calendarZone && status) {
  void enableBookingOptions(callType, date, startTime, calendarZone, status);
}

async function enableBookingOptions(
  callType: HTMLSelectElement,
  date: HTMLSelectElement,
  startTime: HTMLSelectElement,
  calendarZone: HTMLElement,
  status: HTMLElement,
): Promise<void> {
  const requestOptions = { baseUrl: window.location.origin, throwOnError: true } as const;

  try {
    const { data } = await listCallTypes(requestOptions);
    calendarZone.textContent = data.timeZone;
    updateOptions(
      callType,
      data.callTypes.map(
        (type) => new Option(`${type.name} · ${type.durationMinutes} мин`, type.id),
      ),
    );
    status.textContent = data.callTypes.length ? "" : "Типы звонков недоступны.";

    const dateFormatter = new Intl.DateTimeFormat("ru-RU", {
      weekday: "short",
      day: "numeric",
      month: "long",
      timeZone: "UTC",
    });
    const timeFormat = { hour: "2-digit", minute: "2-digit", timeZone: data.timeZone } as const;
    const timeFormatter = new Intl.DateTimeFormat("ru-RU", timeFormat);
    const timeWithOffset = new Intl.DateTimeFormat("ru-RU", {
      ...timeFormat,
      timeZoneName: "shortOffset",
    });
    let days: AvailabilityDay[] = [];
    let availabilityRequest: AbortController | undefined;

    date.addEventListener("change", () => {
      const times = days.find((day) => day.date === date.value)?.startTimes ?? [];
      const labels = times.map((instant) => timeFormatter.format(new Date(instant)));
      updateOptions(
        startTime,
        times.map((instant, index) => {
          const label = labels[index];
          // When clocks move back, the UTC offset distinguishes repeated local times.
          const repeated = labels.indexOf(label) !== labels.lastIndexOf(label);
          return new Option(repeated ? timeWithOffset.format(new Date(instant)) : label, instant);
        }),
      );
    });

    callType.addEventListener("change", async () => {
      availabilityRequest?.abort();
      const request = new AbortController();
      availabilityRequest = request;
      days = [];
      updateOptions(date, []);
      updateOptions(startTime, []);
      status.textContent = "Проверяем доступное время…";

      try {
        const { data: availability } = await getAvailability({
          ...requestOptions,
          query: { callTypeId: callType.value },
          signal: request.signal,
        });
        if (request.signal.aborted) {
          return;
        }
        days = availability.days;
        updateOptions(
          date,
          days.map((day) => new Option(dateFormatter.format(new Date(day.date)), day.date)),
        );
        status.textContent = days.length ? "" : "На весь период записи свободного времени нет.";
      } catch {
        if (!request.signal.aborted) {
          callType.value = "";
          status.textContent = "Не удалось загрузить доступное время. Выберите тип звонка ещё раз.";
        }
      }
    });
  } catch {
    callType.disabled = true;
    status.textContent = "Не удалось загрузить типы звонков. Обновите страницу.";
  }
}

function updateOptions(select: HTMLSelectElement, options: HTMLOptionElement[]): void {
  const placeholder = select.options[0];
  select.replaceChildren(placeholder, ...options);
  select.value = placeholder.value;
  select.disabled = options.length === 0;
}
