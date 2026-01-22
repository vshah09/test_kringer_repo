odoo.define('verts_v16_workcenter.Dashboard', function(require) {
    "use strict";
    var AbstractAction = require('web.AbstractAction');
    var core = require('web.core');
    var QWeb = core.qweb;
    var ajax = require('web.ajax');
    var rpc = require('web.rpc');
    const Dialog = require('web.Dialog');
    var _t = core._t;
    var session = require('web.session');
    var web_client = require('web.web_client');
    var abstractView = require('web.AbstractView');



    var MrpDashboard = AbstractAction.extend({
        template: 'MrpDashboard',
        events: {
            'click #filter_apply': 'filter_apply',
            'change #workcenter_date_filter': 'filter_dates',
            'click #workcenter_id': 'onClick_WorkCenter'
        },

        init: function(parent, context) {
            this._super(parent, context);
        },

        willStart: function() {
            var self = this;
            return $.when(this._super()).then(function() {
            });
        },

        start: function() {
            var self = this;
            this.set("title", 'Dashboard');
            return this._super().then(function() {
                self.render_dashboards();
            });
        },

        render_dashboards: function() {
            var today = moment();
            var startDate = today.format('YYYY-MM-DD');
            var endDate = today.endOf('week').format('YYYY-MM-DD');
            var self = this;
            _.each(['DashboardFilter'], function(template) {
                self.$('.o_mrp_dashboard').append(QWeb.render(template, {
                    applied: true,
                    startDate: startDate,
                    endDate: endDate
                }));
            });
            self.filter_dates();

        },

        onClick_WorkCenter: function(e){
            var self = this;
            let view_id = 0;
            debugger;
            var res_id = parseInt(e.currentTarget.children.workcenter_id.defaultValue)
            fetch(`/workcenter_gantt_view_id`)
              .then(response => response.json())
              .then(data => {
                // Fetched View Id from controller 
                view_id = data['view_id']
                self.do_action({
                    type: 'ir.actions.act_window',
                    name: _t(this.name),
                    target: 'new',
                    res_id: res_id,
                    res_model:  'mrp.workcenter',
                    views: [[view_id, 'form']],
                });
            })
        },


        filter_dates: function() {
         
            var date_filter = $('#workcenter_date_filter').val();

            if (date_filter === "Workcenter_day") {
                var today = moment();
                var startDate = today.format('YYYY-MM-DD');
                var endDate = today.format('YYYY-MM-DD');
                document.getElementById("start_date").value = startDate;
                document.getElementById("end_date").value = endDate;

            }
            if (date_filter === "Workcenter_week") {
                var today = moment();
                var startDate = today.format('YYYY-MM-DD');
                var endDate = today.endOf('week').format('YYYY-MM-DD');
                document.getElementById("start_date").value = startDate;
                document.getElementById("end_date").value = endDate;
            }
            if (date_filter === "Workcenter_month") {
                var today = moment();
                var startDate = today.format('YYYY-MM-DD');
                var endDate = today.endOf('month').format('YYYY-MM-DD');
                document.getElementById("start_date").value = startDate;
                document.getElementById("end_date").value = endDate;

            }
            if (date_filter === "Workcenter_year") {
                var today = moment();
                var startDate = today.format('YYYY-MM-DD');
                var endDate =  today.endOf('year').format('YYYY-MM-DD');
                document.getElementById("start_date").value = startDate;
                document.getElementById("end_date").value = endDate;

            }
        },


        filter_apply: function () {
            var self = this;
            var date_filter = $('#workcenter_date_filter').val();
            var workcenter_selection = $('#workcenter_selection').val();
            var workorder_selection = $('#workorder_selection').val();
            var start_date = $('#start_date').val();
            var end_date = $('#end_date').val();
            if (start_date == "" || end_date == "" || workcenter_selection == "Workcenter_nill") {
                Dialog.alert(this, _t("You have to add start / end date or Type to get result..!!") );
            }
            else{

                this._rpc({
                    model: 'mrp.workorder',
                    method: 'get_workcenter_data',
                    args: [[], start_date, end_date, date_filter, workorder_selection]
                }).then(function(result) {
                    $('.text_notes').addClass('d-none');
                    if (workcenter_selection === 'Workcenter') {
                            $('.o_mrp_dashboard').empty();
                            _.each(['DashboardFilter'], function(template) {
                                self.$('.o_mrp_dashboard').append(QWeb.render(template, {
                                    result: result,
                                    applied: false,
                                }));
                            });

                            _.each(['DashboardMrp'], function(template) {
                                self.$('.o_mrp_dashboard').append(QWeb.render(template, {
                                    result: result,
                                    applied: false,
                                }));
                            });
                    }
                    if (workcenter_selection === 'Workcenter_type'){
                            $('.o_mrp_dashboard').empty();
                            _.each(['DashboardFilter'], function(template) {
                                self.$('.o_mrp_dashboard').append(QWeb.render(template, {
                                    result: result,
                                    applied: false,
                                }));
                            });

                            _.each(['DashboardMrpType'], function(template) {
                            self.$('.o_mrp_dashboard').append(QWeb.render(template, {
                                result: result,
                                applied: false,
                            }));
                        });   
                    }
                    document.getElementById("start_date").value = start_date;
                    document.getElementById("end_date").value = end_date;
                    document.getElementById("workcenter_date_filter").value = date_filter;
                    document.getElementById("workcenter_selection").value = workcenter_selection;
                    document.getElementById("workorder_selection").value = workorder_selection;
                });
            }
        },
    });

    core.action_registry.add('verts_v16_workcenter', MrpDashboard);
    return MrpDashboard;
});