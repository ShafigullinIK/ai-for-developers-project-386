import "@typespec/http";

using TypeSpec.Http;

@service(#{ title: "Call Calendar" })
namespace CallCalendar;

model HealthOk {
  @statusCode statusCode: 200;
  @body body: { status: "ok" };
}

model HealthUnavailable {
  @statusCode statusCode: 503;
  @body body: { status: "unavailable" };
}

@get
@route("/api/health")
op getHealth(): HealthOk | HealthUnavailable;

model CallType {
  id: string;
  name: string;
  durationMinutes: int32;
}

model CallTypes {
  timeZone: string;
  callTypes: CallType[];
}

@get
@route("/api/call-types")
op listCallTypes(): CallTypes;

model AvailabilityDay {
  date: plainDate;
  startTimes: utcDateTime[];
}

model Availability {
  days: AvailabilityDay[];
}

@error
model UnknownCallType {
  @statusCode statusCode: 404;
  @body body: { message: string };
}

@get
@route("/api/availability/{callTypeId}")
op getAvailability(@path callTypeId: string): Availability | UnknownCallType;
