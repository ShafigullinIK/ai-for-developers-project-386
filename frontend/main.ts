import { createBooking, getAvailability, listCallTypes } from "./generated/sdk.gen";
import type { AvailabilityDay, CallType } from "./generated/types.gen";

const form = document.querySelector<HTMLFormElement>("#booking-form");
if (form) {
  void enableBooking(form);
}

async function enableBooking(form: HTMLFormElement): Promise<void> {
  const callType = form.querySelector<HTMLSelectElement>("#call-type");
  const date = form.querySelector<HTMLSelectElement>("#booking-date");
  const startTime = form.querySelector<HTMLSelectElement>("#booking-time");
  const bookingFields = form.querySelector<HTMLFieldSetElement>("#booking-fields");
  const guestFields = form.querySelector<HTMLFieldSetElement>("#guest-fields");
  const summary = form.querySelector<HTMLElement>("#booking-summary");
  const status = form.querySelector<HTMLElement>("#booking-status");
  const calendarZone = document.querySelector<HTMLElement>("#calendar-zone");
  const confirmation = document.querySelector<HTMLElement>("#booking-confirmation");
  const confirmationHeading = document.querySelector<HTMLElement>("#confirmation-heading");
  const confirmationDetails = document.querySelector<HTMLElement>("#confirmation-details");

  if (
    !callType ||
    !date ||
    !startTime ||
    !bookingFields ||
    !guestFields ||
    !summary ||
    !status ||
    !calendarZone ||
    !confirmation ||
    !confirmationHeading ||
    !confirmationDetails
  ) {
    return;
  }

  const baseUrl = window.location.origin;
  const requestOptions = { baseUrl, throwOnError: true } as const;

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

    const dateFormat = { weekday: "short", day: "numeric", month: "long" } as const;
    const dateFormatter = new Intl.DateTimeFormat("ru-RU", { ...dateFormat, timeZone: "UTC" });
    const timeFormat = { hour: "2-digit", minute: "2-digit" } as const;
    const timeFormatter = new Intl.DateTimeFormat("ru-RU", {
      ...timeFormat,
      timeZone: data.timeZone,
    });
    const timeWithOffset = new Intl.DateTimeFormat("ru-RU", {
      ...timeFormat,
      timeZone: data.timeZone,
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
      guestFields.hidden = guestFields.disabled = true;
      status.textContent = "";
    });

    startTime.addEventListener("change", () => {
      const type = data.callTypes.find(({ id }) => id === callType.value);
      const selectedTime = startTime.selectedOptions[0];
      if (!type || !selectedTime?.value) {
        return;
      }
      summary.textContent = bookingDetails(
        type,
        date.selectedOptions[0].text,
        selectedTime.text,
        data.timeZone,
      );
      guestFields.hidden = guestFields.disabled = false;
      status.textContent = "";
    });

    callType.addEventListener("change", async () => {
      availabilityRequest?.abort();
      const request = new AbortController();
      availabilityRequest = request;
      days = [];
      updateOptions(date, []);
      updateOptions(startTime, []);
      guestFields.hidden = guestFields.disabled = true;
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

    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      if (bookingFields.disabled || guestFields.disabled) {
        return;
      }

      const fields = new FormData(form);
      bookingFields.disabled = true;
      status.textContent = "Сохраняем бронирование…";

      try {
        const { data: saved, error } = await createBooking({
          baseUrl,
          headers: { "X-CSRFToken": String(fields.get("csrfmiddlewaretoken") ?? "") },
          body: {
            callTypeId: callType.value,
            startsAt: startTime.value,
            name: String(fields.get("name") ?? ""),
            email: String(fields.get("email") ?? ""),
          },
        });
        if (saved) {
          const startsAt = new Date(saved.startsAt);
          const timeZone = saved.timeZone;
          const savedDate = new Intl.DateTimeFormat("ru-RU", { ...dateFormat, timeZone });
          const savedTime = new Intl.DateTimeFormat("ru-RU", {
            ...timeFormat,
            timeZone,
            timeZoneName: "shortOffset",
          });
          confirmationDetails.textContent = bookingDetails(
            saved.callType,
            savedDate.format(startsAt),
            savedTime.format(startsAt),
            timeZone,
          );
          calendarZone.textContent = timeZone;
          form.hidden = true;
          confirmation.hidden = false;
          confirmationHeading.focus();
          return;
        }

        if (error && typeof error === "object" && typeof error.message === "string") {
          const fieldErrors = "errors" in error ? Object.values(error.errors ?? {}) : [];
          status.textContent = fieldErrors.join(" ") || error.message;
        } else {
          status.textContent = "Не удалось сохранить бронирование. Попробуйте ещё раз.";
        }
      } catch {
        status.textContent = "Не удалось сохранить бронирование. Попробуйте ещё раз.";
      } finally {
        bookingFields.disabled = false;
      }
    });
  } catch {
    callType.disabled = true;
    status.textContent = "Не удалось загрузить типы звонков. Обновите страницу.";
  }
}

function bookingDetails(type: CallType, date: string, time: string, timeZone: string): string {
  return `${type.name} · ${date} · ${time} · ${type.durationMinutes} мин · ${timeZone}`;
}

function updateOptions(select: HTMLSelectElement, options: HTMLOptionElement[]): void {
  const placeholder = select.options[0];
  select.replaceChildren(placeholder, ...options);
  select.value = placeholder.value;
  select.disabled = options.length === 0;
}
