import { useNavigate } from "react-router-dom";
import RegistrationForm from "./RegistrationForm.jsx";

export default function PhoneRegistration() {
  const navigate = useNavigate();
  return (
    <div className="page">
      <h1>Get a token</h1>
      <p className="lead">
        Follow your place in the queue from your phone. Lost your token? Enter the same name and
        phone number to get it back.
      </p>
      <RegistrationForm
        source="phone"
        onRegistered={({ outcome, token }) =>
          navigate(`/t/${token.access_code}`, { state: { outcome } })
        }
      />
    </div>
  );
}
