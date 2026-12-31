# Copyright 2026 OpenSynergy Indonesia
# Copyright 2026 PT. Simetri Sinergi Indonesia
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo import api, fields, models
from odoo.osv import expression


class DocumensoSigningTemplateSigner(models.Model):
    """Define one signer slot within a ``documenso.signing.template``.

    ``partner_code`` is a Python expression evaluated against the source
    document to resolve the actual ``res.partner`` when the template is
    applied to a signature request.
    """

    _name = "documenso.signing.template.signer"
    _description = "Documenso Signing Template Signer"
    _order = "signing_order, id"

    template_id = fields.Many2one(
        comodel_name="documenso.signing.template",
        string="Template",
        required=True,
        ondelete="cascade",
    )
    role = fields.Selection(
        selection=[
            ("SIGNER", "Signer"),
            ("CC", "CC (Copy)"),
            ("APPROVER", "Approver"),
            ("VIEWER", "Viewer"),
        ],
        string="Role",
        default="SIGNER",
        required=True,
    )
    signing_order = fields.Integer(
        string="Signing Order",
        default=1,
        help="Order in which this signer should sign. "
        "Lower numbers sign first. Use the same number for parallel signing.",
    )
    signature_anchor = fields.Char(
        string="Signature Anchor",
        help="Text placeholder in the py3o template that Documenso will use "
        "to position the signature field. E.g. {{SIGN_1}}, {{SIGN_DIRECTOR}}.",
    )
    signature_width = fields.Float(
        string="Signature Width (%)",
        help="Custom width of the signature field as a percentage of the page width (0–100). "
        "Leave at 0 to use the default minimum of 15%.",
    )
    signature_height = fields.Float(
        string="Signature Height (%)",
        help="Custom height of the signature field as a percentage of the page height (0–100). "
        "Leave at 0 to use the default minimum of 3%.",
    )
    partner_code = fields.Text(
        string="Partner Python Code",
        required=True,
        help="Python expression that resolves to the res.partner for this signer.\n"
        "Available variables:\n"
        "  - document : the source record (env[res_model].browse(res_id) of the "
        "signature request)\n"
        "  - env      : Odoo Environment\n"
        "  - time, datetime, dateutil, timezone, float_compare, "
        "b64encode, b64decode\n\n"
        "Examples:\n"
        "  document.partner_id\n"
        "  document.employee_id.user_id.partner_id\n"
        "  env.ref('base.res_partner_1')\n"
        "  env['res.partner'].browse(42)",
    )

    def name_get(self):
        """Build a meaningful display name for each signer slot.

        The model has no ``name`` field, so the label is assembled from the
        template name, the role label and the signing order.

        :return: list of ``(id, display_name)`` tuples.
        :rtype: list
        """
        result = []
        for record in self:
            roles = dict(record._fields["role"]._description_selection(record.env))
            name = "%s - %s (%s)" % (
                record.template_id.name or "/",
                roles.get(record.role, ""),
                record.signing_order,
            )
            result.append((record.id, name))
        return result

    @api.model
    def _name_search(
        self, name, args=None, operator="ilike", limit=100, name_get_uid=None
    ):
        """Search signer slots by template name or signature anchor.

        Negative operators and empty terms fall back to the standard search.

        :param str name: text typed by the user.
        :param list args: extra domain restricting the search.
        :param str operator: comparison operator applied to the fields.
        :param int limit: maximum number of records returned.
        :param int name_get_uid: user used to check access rights.
        :return: matching record ids, as expected by ``name_search``.
        :rtype: list
        """
        if not name or operator in expression.NEGATIVE_TERM_OPERATORS:
            return super()._name_search(
                name,
                args=args,
                operator=operator,
                limit=limit,
                name_get_uid=name_get_uid,
            )
        domain = [
            "|",
            ("template_id.name", operator, name),
            ("signature_anchor", operator, name),
        ]
        return self._search(
            expression.AND([domain, args or []]),
            limit=limit,
            access_rights_uid=name_get_uid,
        )
