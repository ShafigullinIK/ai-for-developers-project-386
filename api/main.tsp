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
