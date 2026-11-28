from django.contrib.auth.forms import AuthenticationForm

INPUT_CLASS = "w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-base sm:text-sm"


class LoginForm(AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs["class"] = INPUT_CLASS
        self.fields["username"].widget.attrs["autocomplete"] = "username"
        self.fields["password"].widget.attrs["autocomplete"] = "current-password"