import type { ApiErrorDetail } from "../api/types";
import type { Messages } from "../i18n/provider";

export function findFieldError(
  errors: ApiErrorDetail[],
  field: string,
): ApiErrorDetail | undefined {
  return errors.find((detail) => detail.field === field);
}

export function localizedErrorReason(
  detail: ApiErrorDetail,
  messages: Messages,
): string {
  switch (detail.code) {
    case "must_be_positive":
      return messages.errorMustBePositive;
    case "must_be_at_least_one":
      return messages.errorAtLeastOne;
    case "must_be_whole_unit":
      return messages.errorWholeUnit;
    case "must_be_unique":
      return messages.errorUnique;
    case "request_validation_failed":
      return messages.errorRequestValidation;
    case "domain_validation_failed":
      return messages.errorDomainValidation;
    case "unknown_api_error":
      return messages.errorUnknown;
    default:
      return messages.errorInvalidValue;
  }
}
