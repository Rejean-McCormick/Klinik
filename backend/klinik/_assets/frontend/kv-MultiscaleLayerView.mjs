import "./k-8a92fa8d1e8841133073.mjs";
import "./k-5b6f74f30f0d1393e1ef.mjs";
import * as $ from "./k-81ef72265b18f116148b.mjs";

var root = $.from_html(`<button> </button>`);
var root_1 = $.from_html(`<section class="scale-column" role="listitem"><header><small> </small><strong> </strong><span> </span></header> <div class="scale-members"></div></section>`);
var root_2 = $.from_html(`<p class="empty-renderer">No visible groups.</p>`);
var root_3 = $.from_html(`<div class="renderer-edge"><button> </button><span>↔</span><button> </button><small> </small></div>`);
var root_4 = $.from_html(`<details><summary> </summary><div class="renderer-stack compact-stack"></div></details>`);
var root_5 = $.from_html(`<div class="renderer-stack" data-renderer="multiscale-layer"><div class="scale-board" role="list" aria-label="Visible documentary groups"></div> <!></div>`);

export default function MultiscaleLayerView($$anchor, $$props) {
	$.push($$props, false);

	const byLayer = $.mutable_source();
	const byId = $.mutable_source();
	const layerById = $.mutable_source();
	let data = $.prop($$props, 'data', 8);
	let inspect = $.prop($$props, 'inspect', 8, () => {});

	$.legacy_pre_effect(() => ($.deep_read_state(data())), () => {
		$.set(byLayer, (data().memberships || []).reduce(
			(map, item) => {
				(map[item.layerId] ??= []).push(item.entityId);

				return map;
			},
			{}
		));
	});

	$.legacy_pre_effect(() => ($.deep_read_state(data())), () => {
		$.set(byId, Object.fromEntries((data().nodes || []).map((node) => [node.id, node])));
	});

	$.legacy_pre_effect(() => ($.deep_read_state(data())), () => {
		$.set(layerById, Object.fromEntries((data().layers || []).map((layer) => [layer.id, layer])));
	});

	$.legacy_pre_effect_reset();
	$.init();

	var div = root_5();
	var div_1 = $.child(div);

	$.each(
		div_1,
		5,
		() => (
			$.deep_read_state(data()),
			$.untrack(() => data().layers || [])
		),
		$.index,
		($$anchor, layer) => {
			var section = root_1();
			var header = $.child(section);
			var small = $.child(header);
			var text = $.only_child(small, true);
			var strong = $.sibling(small);
			var text_1 = $.only_child(strong, true);
			var span = $.sibling(strong);
			var text_2 = $.only_child(span, true);

			$.reset(header);

			var div_2 = $.sibling(header, 2);

			$.each(
				div_2,
				5,
				() => (
					$.get(byLayer),
					$.get(layer),
					$.untrack(() => [...new Set($.get(byLayer)[$.get(layer).id] || [])])
				),
				$.index,
				($$anchor, id) => {
					var button = root();
					var text_3 = $.only_child(button, true);

					$.template_effect(() => $.set_text(text_3, (
						$.get(byId),
						$.get(id),
						$.untrack(() => $.get(byId)[$.get(id)]?.label || $.get(id))
					)));

					$.event('click', button, () => inspect()($.get(id)));
					$.append($$anchor, button);
				}
			);

			$.reset(div_2);
			$.reset(section);

			$.template_effect(() => {
				$.set_text(text, ($.get(layer), $.untrack(() => $.get(layer).axis)));
				$.set_text(text_1, ($.get(layer), $.untrack(() => $.get(layer).label)));

				$.set_text(text_2, (
					$.get(byLayer),
					$.get(layer),
					$.untrack(() => new Set($.get(byLayer)[$.get(layer).id] || []).size)
				));
			});

			$.append($$anchor, section);
		},
		($$anchor) => {
			var p = root_2();

			$.append($$anchor, p);
		}
	);

	$.reset(div_1);

	var node_1 = $.sibling(div_1, 2);

	{
		var consequent = ($$anchor) => {
			var details = root_4();
			var summary = $.child(details);
			var text_4 = $.only_child(summary);
			var div_3 = $.sibling(summary);

			$.each(
				div_3,
				5,
				() => (
					$.deep_read_state(data()),
					$.untrack(() => data().crossLinks)
				),
				$.index,
				($$anchor, link) => {
					var div_4 = root_3();
					var button_1 = $.child(div_4);
					var text_5 = $.only_child(button_1, true);
					var button_2 = $.sibling(button_1, 2);
					var text_6 = $.only_child(button_2, true);
					var small_1 = $.sibling(button_2);
					var text_7 = $.only_child(small_1, true);

					$.reset(div_4);

					$.template_effect(() => {
						$.set_text(text_5, (
							$.get(byId),
							$.get(link),
							$.untrack(() => $.get(byId)[$.get(link).source]?.label || $.get(link).source)
						));

						$.set_text(text_6, (
							$.get(byId),
							$.get(link),
							$.untrack(() => $.get(byId)[$.get(link).target]?.label || $.get(link).target)
						));

						$.set_text(text_7, (
							$.get(link),
							$.get(layerById),
							$.untrack(() => $.get(link).relationLabel || `${$.get(layerById)[$.get(link).sourceLayer]?.label || ''} → ${$.get(layerById)[$.get(link).targetLayer]?.label || ''}`)
						));
					});

					$.event('click', button_1, () => inspect()($.get(link).source));
					$.event('click', button_2, () => inspect()($.get(link).target));
					$.append($$anchor, div_4);
				}
			);

			$.reset(div_3);
			$.reset(details);

			$.template_effect(() => $.set_text(text_4, `${(
				$.deep_read_state(data()),
				$.untrack(() => data().crossLinks.length)
			) ?? ''} links between groups`));

			$.append($$anchor, details);
		};

		$.if(node_1, ($$render) => {
			if ((
				$.deep_read_state(data()),
				$.untrack(() => data().crossLinks?.length)
			)) $$render(consequent);
		});
	}

	$.reset(div);
	$.append($$anchor, div);
	$.pop();
}