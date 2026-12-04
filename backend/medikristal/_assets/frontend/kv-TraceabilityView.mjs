import "./k-8a92fa8d1e8841133073.mjs";
import "./k-5b6f74f30f0d1393e1ef.mjs";
import * as $ from "./k-81ef72265b18f116148b.mjs";

var root = $.from_html(`<button> </button>`);
var root_1 = $.from_html(`<span> </span>`);
var root_2 = $.from_html(`<div class="renderer-edge trace-edge" role="listitem"><!> <span aria-hidden="true">→</span> <!> <small> </small></div>`);
var root_3 = $.from_html(`<p class="empty-renderer">No evidence trace in this view.</p>`);
var root_4 = $.from_html(`<div class="renderer-stack" data-renderer="traceability" role="list" aria-label="Visible evidence trace"></div>`);

export default function TraceabilityView($$anchor, $$props) {
	$.push($$props, false);

	const byId = $.mutable_source();
	let data = $.prop($$props, 'data', 8);
	let inspect = $.prop($$props, 'inspect', 8, () => {});

	function open(node) {
		if (node?.entityId) inspect()(node.entityId);
	}

	$.legacy_pre_effect(() => ($.deep_read_state(data())), () => {
		$.set(byId, Object.fromEntries((data().nodes || []).map((node) => [node.id, node])));
	});

	$.legacy_pre_effect_reset();
	$.init();

	var div = root_4();

	$.each(
		div,
		5,
		() => (
			$.deep_read_state(data()),
			$.untrack(() => data().edges || [])
		),
		$.index,
		($$anchor, edge) => {
			const source = $.derived_safe_equal(() => (
				$.get(byId),
				$.get(edge),
				$.untrack(() => $.get(byId)[$.get(edge).source])
			));

			const target = $.derived_safe_equal(() => (
				$.get(byId),
				$.get(edge),
				$.untrack(() => $.get(byId)[$.get(edge).target])
			));

			var div_1 = root_2();
			var node_1 = $.child(div_1);

			{
				var consequent = ($$anchor) => {
					var button = root();
					var text = $.only_child(button, true);

					$.template_effect(() => $.set_text(text, (
						$.deep_read_state($.get(source)),
						$.get(edge),
						$.untrack(() => $.get(source).label || $.get(edge).source)
					)));

					$.event('click', button, () => open($.get(source)));
					$.append($$anchor, button);
				};

				var alternate = ($$anchor) => {
					var span = root_1();
					var text_1 = $.only_child(span, true);

					$.template_effect(() => $.set_text(text_1, (
						$.deep_read_state($.get(source)),
						$.get(edge),
						$.untrack(() => $.get(source)?.label || $.get(edge).source)
					)));

					$.append($$anchor, span);
				};

				$.if(node_1, ($$render) => {
					if ((
						$.deep_read_state($.get(source)),
						$.untrack(() => $.get(source)?.entityId)
					)) $$render(consequent); else $$render(alternate, -1);
				});
			}

			var node_2 = $.sibling(node_1, 4);

			{
				var consequent_1 = ($$anchor) => {
					var button_1 = root();
					var text_2 = $.only_child(button_1, true);

					$.template_effect(() => $.set_text(text_2, (
						$.deep_read_state($.get(target)),
						$.get(edge),
						$.untrack(() => $.get(target).label || $.get(edge).target)
					)));

					$.event('click', button_1, () => open($.get(target)));
					$.append($$anchor, button_1);
				};

				var alternate_1 = ($$anchor) => {
					var span_1 = root_1();
					var text_3 = $.only_child(span_1, true);

					$.template_effect(() => $.set_text(text_3, (
						$.deep_read_state($.get(target)),
						$.get(edge),
						$.untrack(() => $.get(target)?.label || $.get(edge).target)
					)));

					$.append($$anchor, span_1);
				};

				$.if(node_2, ($$render) => {
					if ((
						$.deep_read_state($.get(target)),
						$.untrack(() => $.get(target)?.entityId)
					)) $$render(consequent_1); else $$render(alternate_1, -1);
				});
			}

			var small = $.sibling(node_2, 2);
			var text_4 = $.only_child(small, true);

			$.reset(div_1);

			$.template_effect(() => {
				$.set_attribute(div_1, 'data-kind', ($.get(edge), $.untrack(() => $.get(edge).kind)));
				$.set_text(text_4, ($.get(edge), $.untrack(() => $.get(edge).kind)));
			});

			$.append($$anchor, div_1);
		},
		($$anchor) => {
			var p = root_3();

			$.append($$anchor, p);
		}
	);

	$.reset(div);
	$.append($$anchor, div);
	$.pop();
}