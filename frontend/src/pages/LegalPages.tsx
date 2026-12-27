function LegalLayout({ title, updated, children }: { title: string; updated: string; children: React.ReactNode }) {
  return (
    <div className="container py-14 max-w-3xl space-y-6">
      <div className="rounded-2xl border border-amber-200 bg-amber-50 px-5 py-3 text-xs text-amber-900">
        <strong>Placeholder Notice:</strong> The policy below is provided as a template for this demonstration application and has not been reviewed by legal counsel. Replace with counsel-reviewed terms before operating commercially.
      </div>
      <div>
        <h1 className="text-3xl font-semibold tracking-tight">{title}</h1>
        <p className="text-xs text-[#78746C] mt-1">Last updated: {updated}</p>
      </div>
      <div className="space-y-5 text-sm leading-relaxed text-[#44423E]">{children}</div>
    </div>
  );
}

export function PrivacyPolicyPage() {
  return (
    <LegalLayout title="Privacy Policy" updated="December 2026">
      <p>KORA collects only the account, shipping, and order metadata required to fulfill purchases, issue GST invoices, and provide order support.</p>
      <h2 className="text-lg font-semibold text-[#141413]">Payment Data</h2>
      <p>Card numbers, CVVs, and banking credentials are never collected or stored by KORA servers. Payments are processed via Razorpay using server-side order creation and cryptographic signature verification.</p>
      <h2 className="text-lg font-semibold text-[#141413]">Cookies & Authentication</h2>
      <p>We use essential HttpOnly session/JWT cookies and cart session identifiers to preserve authentication state and shopping bag items securely.</p>
    </LegalLayout>
  );
}

export function TermsPage() {
  return (
    <LegalLayout title="Terms & Conditions" updated="December 2026">
      <p>By using this storefront, you agree to provide accurate contact and delivery information and acknowledge that prices, inventory availability, and GST rates are verified server-side at checkout.</p>
      <h2 className="text-lg font-semibold text-[#141413]">Orders & Pricing</h2>
      <p>An order is confirmed only after Cash on Delivery acceptance or verified server-side payment capture. Orders may be cancelled prior to shipment.</p>
      <h2 className="text-lg font-semibold text-[#141413]">Warranty</h2>
      <p>Product warranties cover manufacturing defects as stated on individual product pages.</p>
    </LegalLayout>
  );
}

export function ReturnPolicyPage() {
  return (
    <LegalLayout title="Return & Refund Policy" updated="December 2026">
      <p>Eligible delivered items may be requested for return within 14 calendar days from the delivery date via your Account → Orders page.</p>
      <h2 className="text-lg font-semibold text-[#141413]">Refund Processing</h2>
      <p>Once returned items are received and inspected, refunds are issued back to the original Razorpay payment method within 5–7 business days.</p>
    </LegalLayout>
  );
}
