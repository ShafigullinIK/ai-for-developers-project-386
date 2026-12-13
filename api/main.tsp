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

model CatalogCallType extends CallType {
  description: string;
}

model CallTypes {
  timeZone: string;
  callTypes: CatalogCallType[];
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
@route("/api/availability")
op getAvailability(@query callTypeId: string): Availability | UnknownCallType;

model BookingRequest {
  @maxLength(64) callTypeId: string;
  startsAt: utcDateTime;
  @maxLength(150) name: string;
  @maxLength(254) email: string;
}

model BookingConfirmation {
  callType: CallType;
  startsAt: utcDateTime;
  endsAt: utcDateTime;
  timeZone: string;
}

model BookingCreated {
  @statusCode statusCode: 201;
  @body body: BookingConfirmation;
}

@error
model BookingValidationError {
  @statusCode statusCode: 400;
  @body body: {
    code: "invalid_request" | "invalid_fields" | "start_in_past";
    message: string;
    errors?: {
      callTypeId?: string;
      startsAt?: string;
      name?: string;
      email?: string;
    };
  };
}

@error
model BookingConflict {
  @statusCode statusCode: 409;
  @body body: { message: string };
}

@post
@route("/api/bookings")
op createBooking(@body booking: BookingRequest):
  BookingCreated | BookingValidationError | BookingConflict;

model UpcomingBooking {
  startsAt: utcDateTime;
  endsAt: utcDateTime;
  callType: {
    id: string;
    name: string | null;
  };
  guestName: string | null;
  guestEmail: string | null;
}

model UpcomingBookings {
  timeZone: string;
  bookings: UpcomingBooking[];
}

@get
@route("/api/bookings/upcoming")
op listUpcomingBookings(): UpcomingBookings;
